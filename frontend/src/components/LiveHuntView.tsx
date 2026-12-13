import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowUpRight,
  CheckCircle2,
  Globe,
  Loader2,
  Play,
  SlidersHorizontal,
  XCircle,
} from "lucide-react";
import { api, extractDomain } from "../api/client";
import { IT_ROLE_PRESETS } from "../data/presets";
import type { HuntTriggerRequest, SearchSource, SeniorityLevel } from "../types/api";

interface LiveHuntViewProps {
  selectedRunId: string | null;
  onRunStarted: (runId: string) => void;
  onSelectJob: (jobId: string) => void;
  defaultQueries: string[];
  defaultRegions: string[];
  defaultDisallowedSeniorities: string[];
  defaultMinScore: number;
}

const ALL_SENIORITIES: SeniorityLevel[] = [
  "estagio",
  "trainee",
  "junior",
  "pleno",
  "senior",
];

const SOURCE_OPTIONS: Array<{ id: SearchSource; label: string }> = [
  { id: "all", label: "Todas as fontes" },
  { id: "linkedin", label: "LinkedIn" },
  { id: "gupy", label: "Gupy" },
  { id: "indeed", label: "Indeed" },
  { id: "greenhouse", label: "Greenhouse / Lever" },
];

const PIPELINE_STEPS = [
  { num: "01", name: "Collector", desc: "Tavily / SerpApi + Dedup SHA-256" },
  { num: "02", name: "Parser", desc: "Gemini Structured Output (ParsedJob)" },
  { num: "03", name: "Gatekeeper", desc: "Regras deterministicas (0 tokens)" },
  { num: "04", name: "RAG Matcher", desc: "pgvector Hibrido + MatchResult" },
  { num: "05", name: "Notifier", desc: "PostgreSQL + Alerta score >= meta" },
];

export function LiveHuntView({
  selectedRunId,
  onRunStarted,
  onSelectJob,
  defaultQueries,
  defaultRegions,
  defaultDisallowedSeniorities,
  defaultMinScore,
}: LiveHuntViewProps) {
  const queryClient = useQueryClient();

  const [queriesText, setQueriesText] = useState(
    defaultQueries.length > 0
      ? defaultQueries.join("\n")
      : "vaga ai engineer junior remoto\nvaga engenheiro de ia llm rag langgraph junior remoto"
  );
  const [regionsText, setRegionsText] = useState(
    defaultRegions.length > 0 ? defaultRegions.join(", ") : "manaus, am, amazonas"
  );
  const [disallowed, setDisallowed] = useState<SeniorityLevel[]>(
    (defaultDisallowedSeniorities.length > 0
      ? defaultDisallowedSeniorities
      : ["pleno", "senior"]) as SeniorityLevel[]
  );
  const [minScore, setMinScore] = useState<number>(defaultMinScore || 75);
  const [selectedSources, setSelectedSources] = useState<SearchSource[]>(["all"]);
  const [showAdvanced, setShowAdvanced] = useState(false);

  const triggerMutation = useMutation({
    mutationFn: (payload: HuntTriggerRequest) => api.triggerHunt(payload),
    onSuccess: (data) => {
      onRunStarted(data.run_id);
      void queryClient.invalidateQueries({ queryKey: ["hunts"] });
    },
  });

  const { data: huntStatus } = useQuery({
    queryKey: ["hunt-status", selectedRunId],
    queryFn: () => api.getHuntStatus(selectedRunId!),
    enabled: Boolean(selectedRunId),
    refetchInterval: (query) => {
      const st = query.state.data?.status;
      return st === "queued" || st === "running" ? 2500 : false;
    },
  });

  const isRunning = huntStatus?.status === "queued" || huntStatus?.status === "running";

  // Live stream of jobs discovered during this exact hunt run
  const { data: runJobsData } = useQuery({
    queryKey: ["jobs", { run_id: selectedRunId, limit: 50 }],
    queryFn: () => api.listJobs({ run_id: selectedRunId, limit: 50 }),
    enabled: Boolean(selectedRunId),
    refetchInterval: isRunning ? 3000 : false,
  });

  useEffect(() => {
    if (huntStatus?.status === "completed") {
      void queryClient.invalidateQueries({ queryKey: ["jobs"] });
      void queryClient.invalidateQueries({ queryKey: ["hunts"] });
      void queryClient.invalidateQueries({ queryKey: ["observability"] });
    }
  }, [huntStatus?.status, queryClient]);

  const handleToggleDisallowed = (level: SeniorityLevel) => {
    setDisallowed((prev) =>
      prev.includes(level) ? prev.filter((item) => item !== level) : [...prev, level]
    );
  };

  const handleToggleSource = (source: SearchSource) => {
    if (source === "all") {
      setSelectedSources(["all"]);
      return;
    }
    setSelectedSources((prev) => {
      const withoutAll = prev.filter((item) => item !== "all");
      const next = withoutAll.includes(source)
        ? withoutAll.filter((item) => item !== source)
        : [...withoutAll, source];
      return next.length === 0 ? ["all"] : next;
    });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const queries = queriesText
      .split("\n")
      .map((line) => line.trim())
      .filter(Boolean);
    const regions = regionsText
      .split(",")
      .map((r) => r.trim())
      .filter(Boolean);

    triggerMutation.mutate({
      queries: queries.length > 0 ? queries : undefined,
      sources: selectedSources,
      disallowed_seniorities: disallowed,
      allowed_onsite_regions: regions,
      min_notify_score: minScore,
    });
  };

  const runJobs = runJobsData?.items ?? [];
  const discoveredDomains = Array.from(new Set(runJobs.map((j) => extractDomain(j.url))));

  return (
    <div className="space-y-6">
      {/* Launcher Card */}
      <form
        onSubmit={handleSubmit}
        className="rounded-2xl border border-[#222222] bg-surface p-5 md:p-6"
      >
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="font-mono text-[11px] font-semibold tracking-widest text-accent uppercase">
              Disparo Personalizado
            </p>
            <h2 className="mt-0.5 text-lg font-bold text-white">
              Configurar queries e executar agente
            </h2>
          </div>

          <button
            type="button"
            onClick={() => setShowAdvanced(!showAdvanced)}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#282828] bg-[#141414] px-3 py-1.5 text-xs text-zinc-300 transition hover:border-accent/60"
          >
            <SlidersHorizontal className="h-3.5 w-3.5 text-accent" />
            Regras do Gatekeeper
          </button>
        </div>

        {/* 1-click IT Role Presets for Augusto, brother & friends */}
        <div className="mb-4">
          <p className="mb-2 text-xs text-zinc-400">
            Atalhos rapidos por area de TI (preenche as queries automaticamente):
          </p>
          <div className="flex flex-wrap gap-2">
            {IT_ROLE_PRESETS.map((preset) => (
              <button
                key={preset.id}
                type="button"
                onClick={() => {
                  setQueriesText(preset.queries.join("\n"));
                  setDisallowed(preset.disallowedSeniorities);
                }}
                className="cursor-pointer rounded-lg border border-[#262626] bg-[#141414] px-3 py-1.5 text-xs text-zinc-300 transition hover:border-accent hover:text-white"
              >
                {preset.label}
              </button>
            ))}
          </div>
        </div>

        {/* Target Sources selector (LinkedIn, Gupy, Indeed, Greenhouse) */}
        <div className="mb-4">
          <p className="mb-2 text-xs text-zinc-400">
            Fontes de busca (filtre direto no LinkedIn ou combine portais):
          </p>
          <div className="flex flex-wrap gap-2">
            {SOURCE_OPTIONS.map((opt) => {
              const active = selectedSources.includes(opt.id);
              return (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => handleToggleSource(opt.id)}
                  className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                    active
                      ? "border-accent bg-accent/15 text-accent"
                      : "border-[#262626] bg-[#141414] text-zinc-400 hover:border-zinc-500 hover:text-zinc-200"
                  }`}
                >
                  <Globe className="h-3.5 w-3.5" />
                  {opt.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Queries textarea */}
        <label className="block">
          <span className="mb-1.5 block font-mono text-[11px] text-zinc-400 uppercase">
            Queries de busca (uma por linha)
          </span>
          <textarea
            rows={3}
            value={queriesText}
            onChange={(e) => setQueriesText(e.target.value)}
            placeholder="vaga ai engineer junior remoto"
            className="w-full rounded-xl border border-[#262626] bg-[#080808] p-3 font-mono text-xs text-zinc-100 placeholder-zinc-600 outline-none transition focus:border-accent"
          />
        </label>

        {/* Advanced Gatekeeper overrides */}
        {showAdvanced && (
          <div className="mt-4 grid gap-4 rounded-xl border border-[#202020] bg-sidebar p-4 md:grid-cols-3">
            <div>
              <p className="mb-2 font-mono text-[11px] text-zinc-400 uppercase">
                Descartar senioridades
              </p>
              <div className="flex flex-wrap gap-1.5">
                {ALL_SENIORITIES.map((lvl) => {
                  const active = disallowed.includes(lvl);
                  return (
                    <button
                      key={lvl}
                      type="button"
                      onClick={() => handleToggleDisallowed(lvl)}
                      className={`cursor-pointer rounded border px-2 py-1 font-mono text-[11px] uppercase transition ${
                        active
                          ? "border-red-500/50 bg-red-500/15 text-red-300"
                          : "border-[#262626] bg-[#141414] text-zinc-400"
                      }`}
                    >
                      {lvl}
                    </button>
                  );
                })}
              </div>
            </div>

            <div>
              <label className="block">
                <span className="mb-2 block font-mono text-[11px] text-zinc-400 uppercase">
                  Regioes presenciais permitidas
                </span>
                <input
                  type="text"
                  value={regionsText}
                  onChange={(e) => setRegionsText(e.target.value)}
                  className="w-full rounded-lg border border-[#262626] bg-[#141414] px-3 py-1.5 font-mono text-xs text-zinc-200 outline-none focus:border-accent"
                />
              </label>
            </div>

            <div>
              <label className="block">
                <span className="mb-2 block font-mono text-[11px] text-zinc-400 uppercase">
                  Score minimo de aprovacao: <strong className="text-accent">{minScore}</strong>
                </span>
                <input
                  type="range"
                  min={50}
                  max={95}
                  value={minScore}
                  onChange={(e) => setMinScore(Number(e.target.value))}
                  className="w-full accent-accent"
                />
              </label>
            </div>
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          {triggerMutation.isError ? (
            <p className="text-xs text-red-400">
              Erro ao disparar: {(triggerMutation.error as Error).message}
            </p>
          ) : (
            <p className="text-xs text-zinc-500">
              Execucao assincrona via LangGraph StateGraph com resiliencia de taxa (Gemini 2.5 Flash).
            </p>
          )}

          <button
            type="submit"
            disabled={triggerMutation.isPending}
            className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-accent px-5 py-2.5 text-sm font-semibold text-black transition hover:bg-accent-hover disabled:opacity-50"
          >
            {triggerMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Play className="h-4 w-4 fill-current" />
            )}
            Disparar busca agora
          </button>
        </div>
      </form>

      {/* Pipeline 01..05 strip */}
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
        {PIPELINE_STEPS.map((step) => (
          <div
            key={step.num}
            className={`rounded-xl border p-3.5 transition ${
              isRunning
                ? "border-accent/40 bg-[#140e09]"
                : "border-[#1f1f1f] bg-[#0c0c0c]"
            }`}
          >
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs font-bold text-accent">{step.num}</span>
              {isRunning && <span className="h-1.5 w-1.5 animate-ping rounded-full bg-accent" />}
            </div>
            <p className="mt-1 text-sm font-semibold text-white">{step.name}</p>
            <p className="mt-0.5 text-[11px] text-zinc-500">{step.desc}</p>
          </div>
        ))}
      </div>

      {/* Live Run Monitor + Real-Time Source Stream */}
      {huntStatus && (
        <div className="space-y-4 rounded-2xl border border-[#222222] bg-[#0d0d0d] p-5">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1d1d1d] pb-4">
            <div>
              <div className="flex items-center gap-2">
                {isRunning ? (
                  <Loader2 className="h-4 w-4 animate-spin text-accent" />
                ) : huntStatus.status === "completed" ? (
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                ) : (
                  <XCircle className="h-4 w-4 text-red-400" />
                )}
                <h3 className="text-base font-bold text-white">
                  Execucao{" "}
                  <span className="font-mono text-sm text-accent">
                    {huntStatus.run_id.slice(0, 8)}
                  </span>
                </h3>
                <span className="rounded-full border border-[#2a2a2a] bg-[#161616] px-2.5 py-0.5 font-mono text-[10px] text-zinc-300 uppercase">
                  {huntStatus.status}
                </span>
              </div>
              <p className="mt-1 font-mono text-xs text-zinc-500">
                Queries: {huntStatus.queries.join(" | ")}
              </p>
            </div>

            {/* Live Counters */}
            <div className="flex flex-wrap gap-2 font-mono text-xs">
              <div className="rounded-lg border border-[#222222] bg-[#141414] px-3 py-1.5">
                <span className="text-zinc-500">Coletadas: </span>
                <strong className="text-white">{huntStatus.collected_count}</strong>
              </div>
              <div className="rounded-lg border border-[#222222] bg-[#141414] px-3 py-1.5">
                <span className="text-zinc-500">Dedup: </span>
                <strong className="text-zinc-300">{huntStatus.deduplicated_count}</strong>
              </div>
              <div className="rounded-lg border border-[#222222] bg-[#141414] px-3 py-1.5">
                <span className="text-zinc-500">Filtradas: </span>
                <strong className="text-amber-400">{huntStatus.filtered_count}</strong>
              </div>
              <div className="rounded-lg border border-accent/30 bg-accent/10 px-3 py-1.5">
                <span className="text-accent/80">Aprovadas: </span>
                <strong className="text-accent">{huntStatus.approved_count}</strong>
              </div>
            </div>
          </div>

          {huntStatus.error_message && (
            <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 font-mono text-xs text-red-300">
              Erro: {huntStatus.error_message}
            </div>
          )}

          {/* Sources captured in this run */}
          <div>
            <p className="mb-2 font-mono text-[11px] font-semibold tracking-wider text-zinc-400 uppercase">
              Fontes capturadas em tempo real ({discoveredDomains.length})
            </p>
            {discoveredDomains.length === 0 ? (
              <p className="text-xs text-zinc-500">
                {isRunning
                  ? "Consultando Tavily e avaliando vagas com Gemini + pgvector..."
                  : "Nenhuma nova vaga persistida nesta execucao (todas duplicadas ou filtradas)."}
              </p>
            ) : (
              <div className="mb-4 flex flex-wrap gap-2">
                {discoveredDomains.map((domain) => (
                  <span
                    key={domain}
                    className="inline-flex items-center gap-1.5 rounded-full border border-accent/30 bg-accent/10 px-3 py-1 font-mono text-xs text-accent"
                  >
                    <Globe className="h-3.5 w-3.5" />
                    {domain}
                  </span>
                ))}
              </div>
            )}

            {/* Live job feed */}
            {runJobs.length > 0 && (
              <div className="space-y-2">
                {runJobs.map((job) => (
                  <div
                    key={job.id}
                    onClick={() => onSelectJob(job.id)}
                    className="flex cursor-pointer flex-wrap items-center justify-between gap-3 rounded-xl border border-[#1f1f1f] bg-[#121212] px-4 py-3 transition hover:border-accent/50"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-xs font-bold text-accent">
                          {job.score} pts
                        </span>
                        <span className="truncate text-sm font-semibold text-white">
                          {job.title}
                        </span>
                      </div>
                      <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-zinc-400">
                        <span>{job.company}</span>
                        <span>|</span>
                        <span className="font-mono text-accent/90">
                          {extractDomain(job.url)}
                        </span>
                        <span>|</span>
                        <span className="font-mono uppercase">{job.work_model}</span>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded-full px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                          job.is_compatible
                            ? "bg-emerald-500/15 text-emerald-400"
                            : "bg-red-500/15 text-red-400"
                        }`}
                      >
                        {job.is_compatible ? "COMPATIVEL" : "INCOMPATIVEL"}
                      </span>
                      <a
                        href={job.url}
                        target="_blank"
                        rel="noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="rounded-md border border-[#2a2a2a] p-1.5 text-zinc-400 hover:border-accent hover:text-accent"
                      >
                        <ArrowUpRight className="h-3.5 w-3.5" />
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
            {/* Discarded / Filtered Jobs Transparency Log */}
            {huntStatus.discarded_jobs && huntStatus.discarded_jobs.length > 0 && (
              <div className="mt-5 border-t border-[#1e1e1e] pt-4">
                <p className="mb-2 font-mono text-[11px] font-semibold tracking-wider text-amber-400 uppercase">
                  Vagas descartadas pelo Parser / Gatekeeper ({huntStatus.discarded_jobs.length})
                </p>
                <div className="space-y-1.5">
                  {huntStatus.discarded_jobs.map((item, idx) => (
                    <div
                      key={`${item.url}-${idx}`}
                      className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/20 bg-amber-500/5 px-3 py-2 text-xs"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-amber-500/15 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-amber-300 uppercase">
                            {item.stage}
                          </span>
                          <span className="font-mono text-[11px] text-zinc-300">
                            {extractDomain(item.url)}
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-zinc-400">{item.reason}</p>
                      </div>
                      <a
                        href={item.url}
                        target="_blank"
                        rel="noreferrer"
                        className="shrink-0 rounded border border-[#2a2a2a] p-1 text-zinc-400 hover:border-amber-400 hover:text-amber-300"
                        title="Abrir link da vaga descartada"
                      >
                        <ArrowUpRight className="h-3.5 w-3.5" />
                      </a>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
