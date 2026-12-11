import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  ExternalLink,
  Globe,
  MapPin,
  Sparkles,
  X,
} from "lucide-react";
import { api, extractDomain } from "../api/client";
import type { ApplicationStatus } from "../types/api";

interface JobDetailDrawerProps {
  jobId: string | null;
  onClose: () => void;
  onStatusChange: (jobId: string, status: ApplicationStatus) => void;
}

const STATUS_OPTIONS: Array<{ value: ApplicationStatus; label: string }> = [
  { value: "new", label: "Nova" },
  { value: "saved", label: "Salva" },
  { value: "applied", label: "Aplicada" },
  { value: "discarded", label: "Descartada" },
];

export function JobDetailDrawer({
  jobId,
  onClose,
  onStatusChange,
}: JobDetailDrawerProps) {
  const [copied, setCopied] = useState(false);

  const { data: job, isLoading, error } = useQuery({
    queryKey: ["job-detail", jobId],
    queryFn: () => api.getJobDetail(jobId!),
    enabled: Boolean(jobId),
  });

  if (!jobId) return null;

  const handleCopyHighlights = async () => {
    if (!job?.resume_highlights.length) return;
    await navigator.clipboard.writeText(job.resume_highlights.join("\n- "));
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/75 backdrop-blur-xs">
      <div
        className="fixed inset-0"
        onClick={onClose}
        aria-hidden="true"
      />
      <aside className="relative z-10 flex h-full w-full max-w-2xl flex-col border-l border-[#242424] bg-[#0a0a0a] shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-4 border-b border-[#1f1f1f] px-6 py-5">
          <div className="min-w-0">
            <p className="font-mono text-[11px] tracking-widest text-[#ff7300] uppercase">
              Analise RAG + Gemini
            </p>
            <h2 className="mt-1 truncate text-xl font-bold text-white">
              {job ? job.title : "Carregando vaga..."}
            </h2>
            {job && (
              <div className="mt-1.5 flex flex-wrap items-center gap-3 text-xs text-zinc-400">
                <span className="font-medium text-zinc-200">{job.company}</span>
                <span className="flex items-center gap-1">
                  <Globe className="h-3.5 w-3.5 text-[#ff7300]" />
                  {extractDomain(job.url)}
                </span>
                {job.location && (
                  <span className="flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5 text-zinc-500" />
                    {job.location}
                  </span>
                )}
              </div>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="cursor-pointer rounded-lg border border-[#262626] p-2 text-zinc-400 transition hover:border-zinc-500 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-6 overflow-y-auto px-6 py-5">
          {isLoading && (
            <div className="space-y-3">
              <div className="h-20 animate-pulse rounded-xl bg-[#141414]" />
              <div className="h-32 animate-pulse rounded-xl bg-[#141414]" />
              <div className="h-32 animate-pulse rounded-xl bg-[#141414]" />
            </div>
          )}

          {error && (
            <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
              Erro ao carregar detalhes: {(error as Error).message}
            </div>
          )}

          {job && (
            <>
              {/* Score & Quick Actions */}
              <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#222222] bg-[#121212] p-4">
                <div className="flex items-center gap-4">
                  <div className="flex h-14 w-14 flex-col items-center justify-center rounded-xl border border-[#ff7300]/40 bg-[#ff7300]/10">
                    <span className="font-mono text-xl font-bold text-[#ff7300]">
                      {job.match_result.score}
                    </span>
                    <span className="font-mono text-[9px] text-zinc-400">/100</span>
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span
                        className={`rounded-full px-2.5 py-0.5 font-mono text-[11px] font-semibold ${
                          job.match_result.is_compatible
                            ? "bg-emerald-500/15 text-emerald-400"
                            : "bg-red-500/15 text-red-400"
                        }`}
                      >
                        {job.match_result.is_compatible ? "COMPATIVEL" : "INCOMPATIVEL"}
                      </span>
                      <span className="rounded-full border border-[#2a2a2a] bg-[#181818] px-2.5 py-0.5 font-mono text-[11px] text-zinc-300 uppercase">
                        {job.seniority}
                      </span>
                      <span className="rounded-full border border-[#2a2a2a] bg-[#181818] px-2.5 py-0.5 font-mono text-[11px] text-zinc-300 uppercase">
                        {job.work_model}
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-zinc-500">
                      Notificada: {job.notified ? "Sim (score >= 75)" : "Nao"}
                    </p>
                  </div>
                </div>

                <a
                  href={job.url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 rounded-lg bg-[#ff7300] px-4 py-2 text-xs font-semibold text-black transition hover:bg-[#ff851f]"
                >
                  Abrir vaga original
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>

              {/* Status selector */}
              <div>
                <p className="mb-2 font-mono text-[11px] font-semibold tracking-wider text-zinc-500 uppercase">
                  Status da Candidatura
                </p>
                <div className="grid grid-cols-4 gap-2">
                  {STATUS_OPTIONS.map((opt) => {
                    const active = job.application_status === opt.value;
                    return (
                      <button
                        key={opt.value}
                        type="button"
                        onClick={() => onStatusChange(job.id, opt.value)}
                        className={`cursor-pointer rounded-lg border px-3 py-2 text-xs font-medium transition ${
                          active
                            ? "border-[#ff7300] bg-[#ff7300]/15 text-[#ff7300]"
                            : "border-[#242424] bg-[#111111] text-zinc-400 hover:border-zinc-600 hover:text-zinc-200"
                        }`}
                      >
                        {opt.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* 01 Reasoning */}
              <div className="rounded-xl border border-[#222222] bg-[#111111] p-4">
                <div className="mb-2 flex items-center gap-2">
                  <span className="font-mono text-xs font-bold text-[#ff7300]">01</span>
                  <h3 className="text-sm font-semibold text-white">Raciocinio da Avaliacao</h3>
                </div>
                <p className="text-sm leading-relaxed text-zinc-300">
                  {job.match_result.reasoning}
                </p>
              </div>

              {/* 02 Matched Skills vs Gaps */}
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-xl border border-[#222222] bg-[#111111] p-4">
                  <div className="mb-3 flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-[#ff7300]">02</span>
                    <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                    <h3 className="text-sm font-semibold text-white">Skills Alinhadas</h3>
                  </div>
                  {job.match_result.matched_skills.length === 0 ? (
                    <p className="text-xs text-zinc-500">Nenhuma skill alinhada listada.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {job.match_result.matched_skills.map((skill) => (
                        <span
                          key={skill}
                          className="rounded-md border border-emerald-500/25 bg-emerald-500/10 px-2 py-1 font-mono text-[11px] text-emerald-300"
                        >
                          {skill}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                <div className="rounded-xl border border-[#222222] bg-[#111111] p-4">
                  <div className="mb-3 flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-amber-400" />
                    <h3 className="text-sm font-semibold text-white">Gaps Identificados</h3>
                  </div>
                  {job.missing_gaps.length === 0 ? (
                    <p className="text-xs text-emerald-400">Nenhum gap critico identificado.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {job.missing_gaps.map((gap) => (
                        <span
                          key={gap}
                          className="rounded-md border border-amber-500/25 bg-amber-500/10 px-2 py-1 font-mono text-[11px] text-amber-300"
                        >
                          {gap}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* 03 Resume Highlights */}
              <div className="rounded-xl border border-[#222222] bg-[#111111] p-4">
                <div className="mb-3 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-[#ff7300]">03</span>
                    <Sparkles className="h-4 w-4 text-[#ff7300]" />
                    <h3 className="text-sm font-semibold text-white">
                      Destaques para seu Curriculo
                    </h3>
                  </div>
                  {job.resume_highlights.length > 0 && (
                    <button
                      type="button"
                      onClick={handleCopyHighlights}
                      className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-[#2a2a2a] bg-[#181818] px-2.5 py-1 text-[11px] text-zinc-300 transition hover:border-[#ff7300]/60 hover:text-white"
                    >
                      {copied ? (
                        <>
                          <Check className="h-3 w-3 text-emerald-400" />
                          Copiado
                        </>
                      ) : (
                        <>
                          <Copy className="h-3 w-3" />
                          Copiar
                        </>
                      )}
                    </button>
                  )}
                </div>
                {job.resume_highlights.length === 0 ? (
                  <p className="text-xs text-zinc-500">Sem sugestoes especificas para esta vaga.</p>
                ) : (
                  <ul className="space-y-2 text-sm text-zinc-300">
                    {job.resume_highlights.map((item, idx) => (
                      <li key={idx} className="flex gap-2">
                        <span className="font-mono text-xs text-[#ff7300]">-</span>
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Required & Eliminatory */}
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-xl border border-[#1f1f1f] bg-[#0e0e0e] p-4">
                  <h4 className="mb-2 font-mono text-[11px] font-semibold tracking-wider text-zinc-500 uppercase">
                    Skills Requeridas na Vaga
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {job.required_skills.length === 0 ? (
                      <span className="text-xs text-zinc-600">Nao especificadas</span>
                    ) : (
                      job.required_skills.map((s) => (
                        <span
                          key={s}
                          className="rounded border border-[#252525] bg-[#161616] px-2 py-0.5 font-mono text-[11px] text-zinc-300"
                        >
                          {s}
                        </span>
                      ))
                    )}
                  </div>
                </div>

                <div className="rounded-xl border border-[#1f1f1f] bg-[#0e0e0e] p-4">
                  <h4 className="mb-2 font-mono text-[11px] font-semibold tracking-wider text-zinc-500 uppercase">
                    Requisitos Eliminatorios
                  </h4>
                  {job.eliminatory_requirements.length === 0 ? (
                    <span className="text-xs text-zinc-600">Nenhum detectado</span>
                  ) : (
                    <ul className="space-y-1 text-xs text-red-300/90">
                      {job.eliminatory_requirements.map((req, idx) => (
                        <li key={idx}>- {req}</li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}
