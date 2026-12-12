import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  ExternalLink,
  FileText,
  Globe,
  Loader2,
  MapPin,
  Printer,
  RefreshCw,
  Sparkles,
  X,
} from "lucide-react";
import { api, extractDomain } from "../api/client";
import type { ApplicationStatus, TailoredResumeResponse } from "../types/api";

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

function openPrintableResume(resume: TailoredResumeResponse, jobTitle: string) {
  const escaped = resume.markdown_resume
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  const htmlLines = escaped
    .split("\n")
    .map((line) => {
      if (line.startsWith("# ")) return `<h1>${line.slice(2)}</h1>`;
      if (line.startsWith("## ")) return `<h2>${line.slice(3)}</h2>`;
      if (line.startsWith("### ")) return `<h3>${line.slice(4)}</h3>`;
      if (line.startsWith("- ") || line.startsWith("* ")) {
        return `<li>${line.slice(2).replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")}</li>`;
      }
      if (!line.trim()) return "<br/>";
      return `<p>${line.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")}</p>`;
    })
    .join("\n");

  const win = window.open("", "_blank", "width=850,height=1000");
  if (!win) return;
  win.document.write(`<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <title>Curriculo ATS - ${jobTitle}</title>
  <style>
    @page { size: A4; margin: 18mm; }
    body { font-family: Arial, Helvetica, sans-serif; color: #111; line-height: 1.45; font-size: 11pt; max-width: 760px; margin: 0 auto; }
    h1 { font-size: 18pt; margin: 0 0 6px 0; border-bottom: 1.5px solid #222; padding-bottom: 4px; }
    h2 { font-size: 12pt; text-transform: uppercase; letter-spacing: 0.04em; margin: 14px 0 6px 0; border-bottom: 1px solid #ccc; padding-bottom: 2px; }
    h3 { font-size: 11pt; margin: 10px 0 3px 0; }
    p { margin: 4px 0; }
    li { margin: 3px 0 3px 18px; }
  </style>
</head>
<body>${htmlLines}</body>
</html>`);
  win.document.close();
  win.focus();
  win.print();
}

export function JobDetailDrawer({
  jobId,
  onClose,
  onStatusChange,
}: JobDetailDrawerProps) {
  const queryClient = useQueryClient();
  const [copied, setCopied] = useState(false);
  const [copiedMd, setCopiedMd] = useState(false);
  const [copiedCover, setCopiedCover] = useState(false);
  const [resumeLang, setResumeLang] = useState<"pt-BR" | "en-US">("pt-BR");

  const { data: job, isLoading, error } = useQuery({
    queryKey: ["job-detail", jobId],
    queryFn: () => api.getJobDetail(jobId!),
    enabled: Boolean(jobId),
  });

  const { data: cachedResume } = useQuery({
    queryKey: ["job-resume", jobId],
    queryFn: () => api.getTailoredResume(jobId!),
    enabled: Boolean(jobId),
  });

  const resumeMutation = useMutation({
    mutationFn: (force: boolean) =>
      api.generateTailoredResume(jobId!, {
        force_regenerate: force,
        language: resumeLang,
      }),
    onSuccess: (data) => {
      queryClient.setQueryData(["job-resume", jobId], data);
    },
  });

  const activeResume = resumeMutation.data ?? cachedResume ?? null;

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

              {/* 04 Dedicated ATS Resume Agent Section */}
              <div className="rounded-xl border border-[#ff7300]/30 bg-[#120e0a] p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-bold text-[#ff7300]">04</span>
                    <FileText className="h-4 w-4 text-[#ff7300]" />
                    <h3 className="text-sm font-semibold text-white">
                      Resume Agent — Curriculo ATS sob Medida
                    </h3>
                  </div>

                  <div className="flex items-center gap-2">
                    <select
                      value={resumeLang}
                      onChange={(e) => setResumeLang(e.target.value as "pt-BR" | "en-US")}
                      className="rounded-md border border-[#2c2c2c] bg-[#161616] px-2 py-1 font-mono text-[11px] text-zinc-200 outline-none focus:border-[#ff7300]"
                    >
                      <option value="pt-BR">pt-BR</option>
                      <option value="en-US">en-US</option>
                    </select>
                    <button
                      type="button"
                      disabled={resumeMutation.isPending}
                      onClick={() => resumeMutation.mutate(Boolean(activeResume))}
                      className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-[#ff7300] px-3 py-1.5 text-xs font-semibold text-black transition hover:bg-[#ff851f] disabled:opacity-50"
                    >
                      {resumeMutation.isPending ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : activeResume ? (
                        <RefreshCw className="h-3.5 w-3.5" />
                      ) : (
                        <Sparkles className="h-3.5 w-3.5" />
                      )}
                      {activeResume ? "Regenerar ATS" : "Gerar Curriculo ATS"}
                    </button>
                  </div>
                </div>

                {resumeMutation.isError && (
                  <p className="mt-3 text-xs text-red-400">
                    Erro no Resume Agent: {(resumeMutation.error as Error).message}
                  </p>
                )}

                {!activeResume && !resumeMutation.isPending && (
                  <p className="mt-2.5 text-xs text-zinc-400">
                    Gera um curriculo 100% factual baseado no seu perfil no pgvector, espelhando
                    palavras-chave ATS desta vaga e reordenando seus projetos do GitHub por
                    relevancia.
                  </p>
                )}

                {activeResume && (
                  <div className="mt-4 space-y-4 border-t border-[#2a1f16] pt-4">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
                        <span className="rounded-full border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-0.5 font-bold text-emerald-400">
                          ATS SCORE: {activeResume.ats_score}/100
                        </span>
                        <span className="rounded-full border border-[#2a2a2a] bg-[#161616] px-2.5 py-0.5 text-zinc-300">
                          {activeResume.cached ? "CACHE DB" : "RECEM GERADO"}
                        </span>
                        <span className="rounded-full border border-[#2a2a2a] bg-[#161616] px-2.5 py-0.5 text-zinc-400">
                          KEY:{" "}
                          {activeResume.isolated_key_active
                            ? "ISOLADA (RESUME_GEMINI_API_KEY)"
                            : "PRINCIPAL (FALLBACK)"}
                        </span>
                      </div>

                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={async () => {
                            await navigator.clipboard.writeText(activeResume.markdown_resume);
                            setCopiedMd(true);
                            setTimeout(() => setCopiedMd(false), 2000);
                          }}
                          className="inline-flex cursor-pointer items-center gap-1 rounded-md border border-[#2e2e2e] bg-[#171717] px-2.5 py-1 text-[11px] text-zinc-200 hover:border-[#ff7300]"
                        >
                          {copiedMd ? (
                            <Check className="h-3 w-3 text-emerald-400" />
                          ) : (
                            <Copy className="h-3 w-3" />
                          )}
                          {copiedMd ? "Copiado" : "Copiar MD"}
                        </button>
                        <button
                          type="button"
                          onClick={() => openPrintableResume(activeResume, job.title)}
                          className="inline-flex cursor-pointer items-center gap-1 rounded-md border border-[#ff7300]/50 bg-[#ff7300]/15 px-2.5 py-1 text-[11px] font-medium text-[#ff7300] hover:bg-[#ff7300]/25"
                        >
                          <Printer className="h-3 w-3" />
                          Exportar PDF (A4)
                        </button>
                      </div>
                    </div>

                    {activeResume.audit_warnings.length > 0 && (
                      <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-300">
                        <p className="font-semibold">Alertas da Auditoria ATS:</p>
                        <ul className="mt-1 space-y-0.5">
                          {activeResume.audit_warnings.map((w, idx) => (
                            <li key={idx}>- {w}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {/* ATS Keywords */}
                    <div>
                      <p className="mb-1.5 font-mono text-[10px] text-zinc-400 uppercase">
                        Keywords ATS Inseridas
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {activeResume.ats_keywords.map((kw) => (
                          <span
                            key={kw}
                            className="rounded border border-[#ff7300]/30 bg-[#ff7300]/10 px-2 py-0.5 font-mono text-[11px] text-[#ff7300]"
                          >
                            {kw}
                          </span>
                        ))}
                      </div>
                    </div>

                    {/* Cover Note */}
                    <div className="rounded-lg border border-[#242424] bg-[#0b0b0b] p-3">
                      <div className="mb-1.5 flex items-center justify-between">
                        <span className="font-mono text-[10px] text-zinc-400 uppercase">
                          Mensagem Curta de Candidatura (Cover Note)
                        </span>
                        <button
                          type="button"
                          onClick={async () => {
                            await navigator.clipboard.writeText(activeResume.cover_note);
                            setCopiedCover(true);
                            setTimeout(() => setCopiedCover(false), 2000);
                          }}
                          className="inline-flex cursor-pointer items-center gap-1 text-[11px] text-zinc-400 hover:text-white"
                        >
                          {copiedCover ? (
                            <Check className="h-3 w-3 text-emerald-400" />
                          ) : (
                            <Copy className="h-3 w-3" />
                          )}
                          {copiedCover ? "Copiado" : "Copiar"}
                        </button>
                      </div>
                      <p className="text-xs leading-relaxed text-zinc-300">
                        {activeResume.cover_note}
                      </p>
                    </div>

                    {/* Markdown Preview */}
                    <pre className="max-h-72 overflow-y-auto rounded-lg border border-[#222222] bg-[#070707] p-3 font-mono text-[11px] leading-relaxed whitespace-pre-wrap text-zinc-300">
                      {activeResume.markdown_resume}
                    </pre>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}
