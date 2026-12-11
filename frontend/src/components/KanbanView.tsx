import { useState } from "react";
import { ExternalLink, Globe } from "lucide-react";
import { extractDomain } from "../api/client";
import type { ApplicationStatus, JobSummaryResponse } from "../types/api";

interface KanbanViewProps {
  jobs: JobSummaryResponse[];
  onSelectJob: (jobId: string) => void;
  onStatusChange: (jobId: string, status: ApplicationStatus) => void;
}

const COLUMNS: Array<{
  id: ApplicationStatus;
  title: string;
  accent: string;
}> = [
  { id: "new", title: "Novas", accent: "border-t-[#ff7300]" },
  { id: "saved", title: "Salvas", accent: "border-t-sky-500" },
  { id: "applied", title: "Aplicadas", accent: "border-t-emerald-500" },
  { id: "discarded", title: "Descartadas", accent: "border-t-zinc-600" },
];

export function KanbanView({ jobs, onSelectJob, onStatusChange }: KanbanViewProps) {
  const [draggingId, setDraggingId] = useState<string | null>(null);
  const [overCol, setOverCol] = useState<ApplicationStatus | null>(null);

  return (
    <div className="grid gap-4 lg:grid-cols-4">
      {COLUMNS.map((col) => {
        const colJobs = jobs.filter((j) => j.application_status === col.id);
        const isOver = overCol === col.id;
        return (
          <div
            key={col.id}
            onDragOver={(e) => {
              e.preventDefault();
              setOverCol(col.id);
            }}
            onDragLeave={() => setOverCol(null)}
            onDrop={(e) => {
              e.preventDefault();
              setOverCol(null);
              const jobId = e.dataTransfer.getData("text/plain") || draggingId;
              if (jobId) {
                onStatusChange(jobId, col.id);
              }
              setDraggingId(null);
            }}
            className={`flex min-h-[420px] flex-col rounded-xl border border-t-2 ${col.accent} transition ${
              isOver
                ? "border-[#ff7300] bg-[#16110c]"
                : "border-[#202020] bg-[#0b0b0b]"
            }`}
          >
            <div className="flex items-center justify-between border-b border-[#1c1c1c] px-4 py-3">
              <h3 className="text-xs font-semibold tracking-wider text-zinc-200 uppercase">
                {col.title}
              </h3>
              <span className="rounded-full bg-[#1a1a1a] px-2 py-0.5 font-mono text-[11px] text-zinc-400">
                {colJobs.length}
              </span>
            </div>

            <div className="flex-1 space-y-2.5 p-3">
              {colJobs.length === 0 ? (
                <p className="py-8 text-center text-xs text-zinc-600">
                  Arraste uma vaga para ca
                </p>
              ) : (
                colJobs.map((job) => (
                  <div
                    key={job.id}
                    draggable
                    onDragStart={(e) => {
                      e.dataTransfer.setData("text/plain", job.id);
                      setDraggingId(job.id);
                    }}
                    onDragEnd={() => {
                      setDraggingId(null);
                      setOverCol(null);
                    }}
                    onClick={() => onSelectJob(job.id)}
                    className="cursor-grab rounded-lg border border-[#222222] bg-[#121212] p-3 transition hover:border-[#ff7300]/50 active:cursor-grabbing"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <h4 className="line-clamp-2 text-xs font-semibold text-white">
                        {job.title}
                      </h4>
                      <span className="shrink-0 rounded bg-[#ff7300]/15 px-1.5 py-0.5 font-mono text-[11px] font-bold text-[#ff7300]">
                        {job.score}
                      </span>
                    </div>
                    <p className="mt-1 truncate text-[11px] text-zinc-400">{job.company}</p>
                    <div className="mt-2 flex items-center justify-between gap-2 text-[10px] text-zinc-500">
                      <span className="inline-flex items-center gap-1 truncate font-mono">
                        <Globe className="h-3 w-3 shrink-0 text-[#ff7300]" />
                        <span className="truncate">{extractDomain(job.url)}</span>
                      </span>
                      <a
                        href={job.url}
                        target="_blank"
                        rel="noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="text-zinc-500 hover:text-[#ff7300]"
                      >
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
