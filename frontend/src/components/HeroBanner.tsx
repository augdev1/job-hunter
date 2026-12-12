import type { HealthResponse } from "../types/api";

interface HeroBannerProps {
  eyebrow: string;
  title: string;
  subtitle: string;
  health?: HealthResponse;
  isHealthError?: boolean;
}

export function HeroBanner({
  eyebrow,
  title,
  subtitle,
  health,
  isHealthError,
}: HeroBannerProps) {
  const isOnline = !isHealthError && health?.status === "ok" && health?.database === "connected";

  return (
    <section className="halftone-banner relative overflow-hidden rounded-2xl border border-[#222222] px-6 py-6 md:px-8">
      <div className="relative z-10 flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div className="max-w-2xl">
          <div className="mb-2 flex items-center gap-2">
            <span
              className={`h-2 w-2 rounded-full ${
                isOnline ? "bg-accent shadow-[0_0_8px_var(--color-accent)]" : "bg-red-500"
              }`}
            />
            <span className="font-mono text-[11px] font-medium tracking-[0.16em] text-zinc-300 uppercase">
              {eyebrow}
            </span>
          </div>
          <h1 className="text-3xl font-extrabold tracking-tight text-white md:text-4xl">
            {title}
            <span className="text-accent">.</span>
          </h1>
          <p className="mt-2 text-sm text-zinc-400">{subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2 font-mono text-[11px]">
          <span
            className={`rounded-full border px-3 py-1 ${
              isOnline
                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
                : "border-red-500/30 bg-red-500/10 text-red-400"
            }`}
          >
            API: {isOnline ? "ONLINE" : "OFFLINE"}
          </span>
          <span className="rounded-full border border-[#2c2c2c] bg-black/70 px-3 py-1 text-zinc-300">
            DB: {health?.database === "connected" ? "PGVECTOR OK" : "DESCONECTADO"}
          </span>
        </div>
      </div>
    </section>
  );
}
