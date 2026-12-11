import { useQuery } from "@tanstack/react-query";
import { Activity, Clock, Cpu, Database, Globe, Layers } from "lucide-react";
import { api } from "../api/client";
import type { BreakdownItemSchema } from "../types/api";

interface ObservabilityViewProps {
  onSelectRun: (runId: string) => void;
}

function BarSection({
  title,
  items,
  accentClass = "bg-[#ff7300]",
}: {
  title: string;
  items: BreakdownItemSchema[];
  accentClass?: string;
}) {
  const maxVal = Math.max(...items.map((i) => i.count), 1);

  return (
    <div className="rounded-xl border border-[#202020] bg-[#0e0e0e] p-5">
      <h3 className="mb-4 font-mono text-xs font-semibold tracking-wider text-zinc-400 uppercase">
        {title}
      </h3>
      {items.length === 0 ? (
        <p className="text-xs text-zinc-600">Sem dados coletados ainda.</p>
      ) : (
        <div className="space-y-3">
          {items.map((item) => (
            <div key={item.label}>
              <div className="mb-1 flex items-center justify-between text-xs">
                <span className="font-mono text-zinc-300">{item.label}</span>
                <span className="font-mono font-semibold text-white">{item.count}</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-[#1a1a1a]">
                <div
                  className={`h-full rounded-full ${accentClass}`}
                  style={{ width: `${Math.max(6, (item.count / maxVal) * 100)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function ObservabilityView({ onSelectRun }: ObservabilityViewProps) {
  const { data, isLoading, error } = useQuery({
    queryKey: ["observability"],
    queryFn: api.getObservabilitySummary,
    refetchInterval: 10000,
  });

  if (isLoading) {
    return (
      <div className="grid gap-4 md:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="h-28 animate-pulse rounded-xl bg-[#121212]" />
        ))}
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
        Erro ao carregar telemetria: {error ? (error as Error).message : "Sem resposta"}
      </div>
    );
  }

  const successRate =
    data.total_runs > 0 ? Math.round((data.completed_runs / data.total_runs) * 100) : 0;

  return (
    <div className="space-y-6">
      {/* KPI Strip */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-xl border border-[#202020] bg-[#0e0e0e] p-4">
          <div className="flex items-center justify-between text-zinc-500">
            <span className="font-mono text-[10px] uppercase">Total Hunts</span>
            <Activity className="h-4 w-4 text-[#ff7300]" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-white">{data.total_runs}</p>
          <p className="mt-1 text-[11px] text-emerald-400">{successRate}% concluidos</p>
        </div>

        <div className="rounded-xl border border-[#202020] bg-[#0e0e0e] p-4">
          <div className="flex items-center justify-between text-zinc-500">
            <span className="font-mono text-[10px] uppercase">Vagas Avaliadas</span>
            <Layers className="h-4 w-4 text-[#ff7300]" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-white">{data.total_jobs}</p>
          <p className="mt-1 text-[11px] text-zinc-400">
            {data.approved_jobs} aprovadas (score &gt;= meta)
          </p>
        </div>

        <div className="rounded-xl border border-[#202020] bg-[#0e0e0e] p-4">
          <div className="flex items-center justify-between text-zinc-500">
            <span className="font-mono text-[10px] uppercase">Media de Score</span>
            <Cpu className="h-4 w-4 text-[#ff7300]" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-[#ff7300]">{data.avg_score}</p>
          <p className="mt-1 text-[11px] text-zinc-400">
            {data.compatible_jobs} compativeis
          </p>
        </div>

        <div className="rounded-xl border border-[#202020] bg-[#0e0e0e] p-4">
          <div className="flex items-center justify-between text-zinc-500">
            <span className="font-mono text-[10px] uppercase">Latencia Media</span>
            <Clock className="h-4 w-4 text-[#ff7300]" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-white">
            {data.avg_hunt_duration_seconds}s
          </p>
          <p className="mt-1 text-[11px] text-zinc-400">por execucao completa</p>
        </div>

        <div className="rounded-xl border border-[#202020] bg-[#0e0e0e] p-4">
          <div className="flex items-center justify-between text-zinc-500">
            <span className="font-mono text-[10px] uppercase">Chunks pgvector</span>
            <Database className="h-4 w-4 text-[#ff7300]" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-white">
            {data.indexed_profile_chunks}
          </p>
          <p className="mt-1 text-[11px] text-zinc-400">vetores 768d indexados</p>
        </div>
      </div>

      {/* Active AI Stack Bar */}
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-[#202020] bg-[#0c0c0c] px-4 py-3 font-mono text-xs">
        <span className="text-zinc-500">STACK ATIVA:</span>
        <span className="rounded bg-[#181818] px-2.5 py-1 text-[#ff7300]">
          LLM: {data.llm_model}
        </span>
        <span className="rounded bg-[#181818] px-2.5 py-1 text-zinc-200">
          EMBED: {data.embedding_model}
        </span>
        <span className="rounded bg-[#181818] px-2.5 py-1 text-zinc-200">
          SEARCH: {data.search_provider}
        </span>
        <span className="rounded bg-[#181818] px-2.5 py-1 text-zinc-400">
          TRACING: {data.observability_provider}
        </span>
      </div>

      {/* Breakdown Charts */}
      <div className="grid gap-4 lg:grid-cols-2">
        <BarSection
          title="Principais Fontes / Dominios Coletados"
          items={data.top_sources.map((s) => ({ label: s.domain, count: s.count }))}
        />
        <BarSection
          title="Distribuicao por Modelo de Trabalho"
          items={data.work_model_breakdown}
          accentClass="bg-sky-500"
        />
        <BarSection
          title="Distribuicao por Senioridade"
          items={data.seniority_breakdown}
          accentClass="bg-emerald-500"
        />
        <BarSection
          title="Funil de Candidaturas (Kanban)"
          items={data.status_breakdown}
          accentClass="bg-amber-500"
        />
      </div>

      {/* Recent Runs Table */}
      <div className="overflow-hidden rounded-xl border border-[#202020] bg-[#0e0e0e]">
        <div className="flex items-center justify-between border-b border-[#1e1e1e] px-5 py-3.5">
          <div className="flex items-center gap-2">
            <Globe className="h-4 w-4 text-[#ff7300]" />
            <h3 className="font-mono text-xs font-semibold tracking-wider text-zinc-300 uppercase">
              Historico Recente de Execucoes (LangGraph)
            </h3>
          </div>
          <span className="font-mono text-[11px] text-zinc-500">
            Clique em uma linha para inspecionar
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#1c1c1c] bg-[#090909] font-mono text-[10px] text-zinc-500 uppercase">
              <tr>
                <th className="px-4 py-3">Run ID</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Queries</th>
                <th className="px-4 py-3">Coletadas</th>
                <th className="px-4 py-3">Filtradas</th>
                <th className="px-4 py-3">Aprovadas</th>
                <th className="px-4 py-3">Erro</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#181818]">
              {data.recent_runs.map((run) => (
                <tr
                  key={run.run_id}
                  onClick={() => onSelectRun(run.run_id)}
                  className="cursor-pointer transition hover:bg-[#151515]"
                >
                  <td className="px-4 py-3 font-mono text-[#ff7300]">
                    {run.run_id.slice(0, 8)}
                  </td>
                  <td className="px-4 py-3 font-mono uppercase">
                    <span
                      className={`rounded px-2 py-0.5 text-[10px] ${
                        run.status === "completed"
                          ? "bg-emerald-500/15 text-emerald-400"
                          : run.status === "failed"
                            ? "bg-red-500/15 text-red-400"
                            : "bg-[#ff7300]/15 text-[#ff7300]"
                      }`}
                    >
                      {run.status}
                    </span>
                  </td>
                  <td className="max-w-xs truncate px-4 py-3 text-zinc-300">
                    {run.queries.join(", ")}
                  </td>
                  <td className="px-4 py-3 font-mono text-white">{run.collected_count}</td>
                  <td className="px-4 py-3 font-mono text-zinc-400">{run.filtered_count}</td>
                  <td className="px-4 py-3 font-mono font-bold text-[#ff7300]">
                    {run.approved_count}
                  </td>
                  <td className="max-w-xs truncate px-4 py-3 font-mono text-[11px] text-red-400">
                    {run.error_message || "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
