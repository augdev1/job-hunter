import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Database, Loader2, Save, Users } from "lucide-react";
import { api } from "../api/client";
import { IT_ROLE_PRESETS } from "../data/presets";

interface ProfileViewProps {
  userName: string;
  onUserNameChange: (name: string) => void;
}

export function ProfileView({ userName, onUserNameChange }: ProfileViewProps) {
  const queryClient = useQueryClient();
  const { data: profile, isLoading } = useQuery({
    queryKey: ["profile"],
    queryFn: api.getProfile,
  });

  const [candidateText, setCandidateText] = useState("");
  const [portfolioText, setPortfolioText] = useState("");
  const [savedBanner, setSavedBanner] = useState<string | null>(null);

  useEffect(() => {
    if (!profile) return;
    const cand = profile.documents.find((d) => d.filename === "candidate_profile.md");
    const port = profile.documents.find((d) => d.filename === "projects_portfolio.md");
    if (cand) setCandidateText(cand.content);
    if (port) setPortfolioText(port.content);
  }, [profile]);

  const saveMutation = useMutation({
    mutationFn: () =>
      api.updateProfile({
        candidate_profile: candidateText,
        projects_portfolio: portfolioText,
        reingest: true,
      }),
    onSuccess: (res) => {
      setSavedBanner(
        `Perfil salvo e reingerido no pgvector (${res.indexed_chunks} chunks indexados).`
      );
      void queryClient.invalidateQueries({ queryKey: ["profile"] });
      void queryClient.invalidateQueries({ queryKey: ["observability"] });
    },
  });

  if (isLoading) {
    return <div className="h-64 animate-pulse rounded-2xl bg-[#111111]" />;
  }

  return (
    <div className="space-y-6">
      {/* Shared Tool Presets for Brother & IT Friends */}
      <div className="rounded-2xl border border-[#222222] bg-[#0e0e0e] p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Users className="h-4 w-4 text-[#ff7300]" />
            <h2 className="text-base font-bold text-white">
              Presets por Area de TI (Compartilhavel)
            </h2>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#282828] bg-[#141414] px-3 py-1 font-mono text-xs text-zinc-300">
            <Database className="h-3.5 w-3.5 text-[#ff7300]" />
            {profile?.indexed_chunks ?? 0} chunks no pgvector
          </span>
        </div>

        <p className="mb-4 text-xs text-zinc-400">
          Escolha um modelo inicial para adaptar o agente para outra area de TI (ex.: seu irmao ou
          amigos). Voce pode editar livremente os documentos abaixo antes de salvar e reingerir no
          RAG.
        </p>

        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
          {IT_ROLE_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              onClick={() => {
                setCandidateText(preset.candidateTemplate);
                setPortfolioText(preset.portfolioTemplate);
                setSavedBanner(null);
              }}
              className="cursor-pointer rounded-xl border border-[#242424] bg-[#131313] p-3 text-left transition hover:border-[#ff7300]"
            >
              <p className="text-xs font-semibold text-white">{preset.label}</p>
              <p className="mt-1 line-clamp-2 text-[11px] text-zinc-500">{preset.subtitle}</p>
            </button>
          ))}
        </div>

        {/* Local display name */}
        <div className="mt-4 flex flex-wrap items-end gap-4 border-t border-[#1e1e1e] pt-4">
          <label className="w-full max-w-xs">
            <span className="mb-1 block font-mono text-[10px] text-zinc-500 uppercase">
              Nome exibido na barra lateral
            </span>
            <input
              type="text"
              value={userName}
              onChange={(e) => onUserNameChange(e.target.value)}
              className="w-full rounded-lg border border-[#262626] bg-[#090909] px-3 py-2 text-xs text-zinc-100 outline-none focus:border-[#ff7300]"
            />
          </label>
          <div className="font-mono text-[11px] text-zinc-500">
            Regioes presenciais ativas:{" "}
            <span className="text-zinc-300">
              {profile?.allowed_onsite_regions.join(", ") || "Nenhuma"}
            </span>
          </div>
        </div>
      </div>

      {/* Markdown Editors */}
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-2xl border border-[#222222] bg-[#0e0e0e] p-5">
          <div className="mb-2 flex items-center justify-between">
            <span className="font-mono text-xs font-semibold text-[#ff7300]">
              01 / candidate_profile.md
            </span>
            <span className="font-mono text-[10px] text-zinc-500">
              {candidateText.length} chars
            </span>
          </div>
          <textarea
            rows={18}
            value={candidateText}
            onChange={(e) => setCandidateText(e.target.value)}
            className="w-full rounded-xl border border-[#242424] bg-[#070707] p-3.5 font-mono text-xs leading-relaxed text-zinc-200 outline-none focus:border-[#ff7300]"
          />
        </div>

        <div className="rounded-2xl border border-[#222222] bg-[#0e0e0e] p-5">
          <div className="mb-2 flex items-center justify-between">
            <span className="font-mono text-xs font-semibold text-[#ff7300]">
              02 / projects_portfolio.md
            </span>
            <span className="font-mono text-[10px] text-zinc-500">
              {portfolioText.length} chars
            </span>
          </div>
          <textarea
            rows={18}
            value={portfolioText}
            onChange={(e) => setPortfolioText(e.target.value)}
            className="w-full rounded-xl border border-[#242424] bg-[#070707] p-3.5 font-mono text-xs leading-relaxed text-zinc-200 outline-none focus:border-[#ff7300]"
          />
        </div>
      </div>

      {/* Save & Re-ingest Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#222222] bg-[#101010] px-5 py-4">
        <div>
          {savedBanner && (
            <p className="inline-flex items-center gap-2 text-xs text-emerald-400">
              <CheckCircle2 className="h-4 w-4" />
              {savedBanner}
            </p>
          )}
          {saveMutation.isError && (
            <p className="text-xs text-red-400">
              Erro ao salvar: {(saveMutation.error as Error).message}
            </p>
          )}
          {!savedBanner && !saveMutation.isError && (
            <p className="text-xs text-zinc-400">
              Ao salvar, os novos embeddings serao gerados via Gemini e atualizados no pgvector.
            </p>
          )}
        </div>

        <button
          type="button"
          disabled={saveMutation.isPending}
          onClick={() => saveMutation.mutate()}
          className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-[#ff7300] px-5 py-2.5 text-sm font-semibold text-black transition hover:bg-[#ff851f] disabled:opacity-50"
        >
          {saveMutation.isPending ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : (
            <Save className="h-4 w-4" />
          )}
          Salvar e Reingerir no pgvector
        </button>
      </div>
    </div>
  );
}
