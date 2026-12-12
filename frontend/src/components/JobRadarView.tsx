import { Bookmark, Check, ExternalLink, Globe, MapPin, Trash2 } from "lucide-react";
import { extractDomain } from "../api/client";
import type {
  ApplicationStatus,
  JobSummaryResponse,
  SeniorityLevel,
  WorkModel,
} from "../types/api";

interface JobRadarViewProps {
  jobs: JobSummaryResponse[];
  total: number;
  isLoading: boolean;
  minScore: number | null;
  onMinScoreChange: (value: number | null) => void;
  seniority: SeniorityLevel | "";
  onSeniorityChange: (value: SeniorityLevel | "") => void;
  workModel: WorkModel | "";
  onWorkModelChange: (value: WorkModel | "") => void;
  onlyCompatible: boolean;
  onOnlyCompatibleChange: (value: boolean) => void;
  regionalMatchOnly: boolean;
  onRegionalMatchOnlyChange: (value: boolean) => void;
  targetRegion: string;
  onTargetRegionChange: (value: string) => void;
  offset: number;
  limit: number;
  onOffsetChange: (offset: number) => void;
  onSelectJob: (jobId: string) => void;
  onStatusChange: (jobId: string, status: ApplicationStatus) => void;
  onDeleteJob: (jobId: string) => void;
  onClearAllJobs: () => void;
}

function scoreColorClass(score: number): string {
  if (score >= 85) return "border-emerald-500/40 bg-emerald-500/15 text-emerald-400";
  if (score >= 75) return "border-[#ff7300]/40 bg-[#ff7300]/15 text-[#ff7300]";
  if (score >= 50) return "border-amber-500/40 bg-amber-500/10 text-amber-400";
  return "border-red-500/30 bg-red-500/10 text-red-400";
}

export function JobRadarView({
  jobs,
  total,
  isLoading,
  minScore,
  onMinScoreChange,
  seniority,
  onSeniorityChange,
  workModel,
  onWorkModelChange,
  onlyCompatible,
  onOnlyCompatibleChange,
  regionalMatchOnly,
  onRegionalMatchOnlyChange,
  targetRegion,
  onTargetRegionChange,
  offset,
  limit,
  onOffsetChange,
  onSelectJob,
  onStatusChange,
  onDeleteJob,
  onClearAllJobs,
}: JobRadarViewProps) {
  return (
    <div className="space-y-5">
      {/* Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#202020] bg-[#0e0e0e] p-3.5">
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={minScore ?? ""}
            onChange={(e) => onMinScoreChange(e.target.value ? Number(e.target.value) : null)}
            className="rounded-lg border border-[#262626] bg-[#141414] px-3 py-1.5 text-xs text-zinc-200 outline-none focus:border-[#ff7300]"
          >
            <option value="">Score: Todos</option>
            <option value="60">Score 60+</option>
            <option value="75">Score 75+ (Aprovadas)</option>
            <option value="85">Score 85+ (Top Match)</option>
          </select>

          <select
            value={seniority}
            onChange={(e) => onSeniorityChange(e.target.value as SeniorityLevel | "")}
            className="rounded-lg border border-[#262626] bg-[#141414] px-3 py-1.5 text-xs text-zinc-200 outline-none focus:border-[#ff7300]"
          >
            <option value="">Senioridade: Todas</option>
            <option value="estagio">Estagio</option>
            <option value="trainee">Trainee</option>
            <option value="junior">Junior</option>
            <option value="pleno">Pleno</option>
            <option value="senior">Senior</option>
            <option value="nao_informado">Nao informado</option>
          </select>

          <select
            value={workModel}
            disabled={regionalMatchOnly}
            onChange={(e) => onWorkModelChange(e.target.value as WorkModel | "")}
            className="rounded-lg border border-[#262626] bg-[#141414] px-3 py-1.5 text-xs text-zinc-200 outline-none focus:border-[#ff7300] disabled:cursor-not-allowed disabled:opacity-40"
          >
            <option value="">Modelo: Todos</option>
            <option value="remoto">Remoto</option>
            <option value="hibrido">Hibrido</option>
            <option value="presencial">Presencial</option>
            <option value="nao_informado">Nao informado</option>
          </select>

          <button
            type="button"
            onClick={() => onRegionalMatchOnlyChange(!regionalMatchOnly)}
            className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
              regionalMatchOnly
                ? "border-[#ff7300] bg-[#ff7300]/15 text-[#ff7300]"
                : "border-[#262626] bg-[#141414] text-zinc-400 hover:text-zinc-200"
            }`}
          >
            <MapPin className="h-3.5 w-3.5" />
            Remoto ou Hibrido em {targetRegion || "Manaus"}
          </button>

          {regionalMatchOnly && (
            <input
              type="text"
              value={targetRegion}
              onChange={(e) => onTargetRegionChange(e.target.value)}
              placeholder="Cidade (ex: manaus)"
              className="w-32 rounded-lg border border-[#ff7300]/50 bg-[#0d0d0d] px-2.5 py-1.5 font-mono text-xs text-zinc-100 outline-none focus:border-[#ff7300]"
            />
          )}

          <button
            type="button"
            onClick={() => onOnlyCompatibleChange(!onlyCompatible)}
            className={`cursor-pointer rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
              onlyCompatible
                ? "border-[#ff7300] bg-[#ff7300]/15 text-[#ff7300]"
                : "border-[#262626] bg-[#141414] text-zinc-400 hover:text-zinc-200"
            }`}
          >
            Somente compativeis
          </button>
        </div>

        <div className="flex items-center gap-3">
          <span className="font-mono text-xs text-zinc-500">
            {total} {total === 1 ? "vaga encontrada" : "vagas encontradas"}
          </span>
          {total > 0 && (
            <button
              type="button"
              onClick={onClearAllJobs}
              className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-red-500/30 bg-red-500/10 px-2.5 py-1 text-[11px] font-medium text-red-400 transition hover:bg-red-500/20"
            >
              <Trash2 className="h-3 w-3" />
              Apagar todas
            </button>
          )}
        </div>
      </div>

      {/* Job Cards */}
      {isLoading ? (
        <div className="grid gap-3 md:grid-cols-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="h-36 animate-pulse rounded-xl border border-[#1d1d1d] bg-[#101010]" />
          ))}
        </div>
      ) : jobs.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-[#262626] bg-[#0b0b0b] p-12 text-center">
          <p className="text-sm font-medium text-zinc-300">
            Nenhuma vaga corresponde aos filtros atuais.
          </p>
          <p className="mt-1 text-xs text-zinc-500">
            Ajuste os filtros acima ou clique em &quot;Nova busca&quot; para coletar novas vagas.
          </p>
        </div>
      ) : (
        <div className="grid gap-3 md:grid-cols-2">
          {jobs.map((job) => (
            <article
              key={job.id}
              onClick={() => onSelectJob(job.id)}
              className="group flex cursor-pointer flex-col justify-between rounded-xl border border-[#202020] bg-[#101010] p-4 transition hover:border-[#ff7300]/50 hover:bg-[#141414]"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="mb-1.5 flex items-center gap-2">
                    <span className="inline-flex items-center gap-1 rounded border border-[#262626] bg-[#171717] px-2 py-0.5 font-mono text-[10px] text-zinc-400">
                      <Globe className="h-3 w-3 text-[#ff7300]" />
                      {extractDomain(job.url)}
                    </span>
                    <span className="rounded border border-[#262626] bg-[#171717] px-2 py-0.5 font-mono text-[10px] text-zinc-300 uppercase">
                      {job.application_status}
                    </span>
                  </div>
                  <h3 className="truncate text-base font-semibold text-white group-hover:text-[#ff7300]">
                    {job.title}
                  </h3>
                  <p className="mt-0.5 text-xs font-medium text-zinc-400">{job.company}</p>
                </div>

                <div
                  className={`flex h-12 w-12 shrink-0 flex-col items-center justify-center rounded-xl border font-mono ${scoreColorClass(job.score)}`}
                >
                  <span className="text-base font-bold leading-none">{job.score}</span>
                  <span className="text-[9px] opacity-75">pts</span>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#1c1c1c] pt-3">
                <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] text-zinc-400">
                  <span className="rounded bg-[#1a1a1a] px-2 py-0.5 uppercase">
                    {job.seniority}
                  </span>
                  <span className="rounded bg-[#1a1a1a] px-2 py-0.5 uppercase">
                    {job.work_model}
                  </span>
                  {job.location && (
                    <span className="inline-flex items-center gap-1 text-zinc-500">
                      <MapPin className="h-3 w-3" />
                      {job.location}
                    </span>
                  )}
                </div>

                <div
                  className="flex items-center gap-1"
                  onClick={(e) => e.stopPropagation()}
                >
                  <button
                    type="button"
                    title="Salvar vaga"
                    onClick={() => onStatusChange(job.id, "saved")}
                    className={`cursor-pointer rounded-md p-1.5 transition ${
                      job.application_status === "saved"
                        ? "bg-[#ff7300]/20 text-[#ff7300]"
                        : "text-zinc-500 hover:bg-[#1e1e1e] hover:text-zinc-200"
                    }`}
                  >
                    <Bookmark className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    title="Marcar como aplicada"
                    onClick={() => onStatusChange(job.id, "applied")}
                    className={`cursor-pointer rounded-md p-1.5 transition ${
                      job.application_status === "applied"
                        ? "bg-emerald-500/20 text-emerald-400"
                        : "text-zinc-500 hover:bg-[#1e1e1e] hover:text-zinc-200"
                    }`}
                  >
                    <Check className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    title="Apagar vaga definitivamente"
                    onClick={() => onDeleteJob(job.id)}
                    className="cursor-pointer rounded-md p-1.5 text-zinc-500 transition hover:bg-red-500/20 hover:text-red-400"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                  <a
                    href={job.url}
                    target="_blank"
                    rel="noreferrer"
                    title="Abrir link externo"
                    className="rounded-md p-1.5 text-zinc-500 transition hover:bg-[#1e1e1e] hover:text-[#ff7300]"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}

      {/* Pagination */}
      {total > limit && (
        <div className="flex items-center justify-between border-t border-[#1e1e1e] pt-4 text-xs text-zinc-400">
          <span>
            Exibindo {offset + 1} - {Math.min(offset + limit, total)} de {total}
          </span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={offset === 0}
              onClick={() => onOffsetChange(Math.max(0, offset - limit))}
              className="cursor-pointer rounded-lg border border-[#262626] bg-[#121212] px-3 py-1.5 transition hover:border-zinc-500 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Anterior
            </button>
            <button
              type="button"
              disabled={offset + limit >= total}
              onClick={() => onOffsetChange(offset + limit)}
              className="cursor-pointer rounded-lg border border-[#262626] bg-[#121212] px-3 py-1.5 transition hover:border-zinc-500 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Proxima
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
