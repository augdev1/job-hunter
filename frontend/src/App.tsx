import { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { api } from "./api/client";
import { HeroBanner } from "./components/HeroBanner";
import { JobDetailDrawer } from "./components/JobDetailDrawer";
import { JobRadarView } from "./components/JobRadarView";
import { KanbanView } from "./components/KanbanView";
import { LiveHuntView } from "./components/LiveHuntView";
import { ObservabilityView } from "./components/ObservabilityView";
import { ProfileView } from "./components/ProfileView";
import { type NavTab, Sidebar } from "./components/Sidebar";
import type { ApplicationStatus, SeniorityLevel, WorkModel } from "./types/api";

const PAGE_HEADERS: Record<
  NavTab,
  { eyebrow: string; title: string; subtitle: string }
> = {
  radar: {
    eyebrow: "AGENTE ONLINE — GEMINI 2.5 FLASH + PGVECTOR",
    title: "Radar de vagas",
    subtitle:
      "Vagas coletadas, deduplicadas e pontuadas contra seu perfil no pgvector com zero alucinacoes.",
  },
  kanban: {
    eyebrow: "GESTAO DE CANDIDATURAS",
    title: "Kanban de vagas",
    subtitle:
      "Arraste vagas entre colunas para acompanhar o funil de candidaturas em tempo real.",
  },
  "live-hunt": {
    eyebrow: "LANGGRAPH STATEGRAPH EM TEMPO REAL",
    title: "Busca ao vivo",
    subtitle:
      "Configure queries personalizadas, dispare o agente e acompanhe de quais fontes cada vaga esta vindo.",
  },
  observability: {
    eyebrow: "TELEMETRIA OPERACIONAL & RAG",
    title: "Observabilidade",
    subtitle:
      "Metricas de execucao, latencia, fontes coletadas, distribuicao de scores e status do indice vetorial.",
  },
  profile: {
    eyebrow: "CUSTOMIZACAO MULTI-AREA & RAG",
    title: "Perfil & RAG",
    subtitle:
      "Edite seu perfil ou aplique presets de outras areas de TI para compartilhar a ferramenta e reingerir no pgvector.",
  },
};

export function App() {
  const queryClient = useQueryClient();

  const [activeTab, setActiveTab] = useState<NavTab>("radar");
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [searchText, setSearchText] = useState("");
  const [userName, setUserName] = useState(
    () => localStorage.getItem("jobhunter_user_name") || "Augusto Sousa"
  );

  // Radar filters
  const [minScore, setMinScore] = useState<number | null>(null);
  const [seniority, setSeniority] = useState<SeniorityLevel | "">("");
  const [workModel, setWorkModel] = useState<WorkModel | "">("");
  const [onlyCompatible, setOnlyCompatible] = useState(false);
  const [regionalMatchOnly, setRegionalMatchOnly] = useState(false);
  const [targetRegion, setTargetRegion] = useState("manaus");
  const [offset, setOffset] = useState(0);
  const limit = 20;

  const { data: health, isError: isHealthError } = useQuery({
    queryKey: ["health"],
    queryFn: api.getHealth,
    refetchInterval: 30000,
    retry: 1,
  });

  const { data: huntsData } = useQuery({
    queryKey: ["hunts"],
    queryFn: () => api.listHunts(20, 0),
    refetchInterval: 10000,
  });

  const { data: profileConfig } = useQuery({
    queryKey: ["profile"],
    queryFn: api.getProfile,
  });

  const {
    data: jobsData,
    isLoading: isJobsLoading,
    isFetching: isJobsFetching,
  } = useQuery({
    queryKey: [
      "jobs",
      {
        limit: activeTab === "kanban" ? 100 : limit,
        offset: activeTab === "kanban" ? 0 : offset,
        min_score: minScore,
        seniority,
        work_model: workModel,
        is_compatible: onlyCompatible ? true : null,
        regional_match_only: regionalMatchOnly,
        target_region: targetRegion,
      },
    ],
    queryFn: () => {
      if (regionalMatchOnly && activeTab !== "kanban") {
        return api.listJobsRegionalMatch({
          region: targetRegion || "manaus",
          limit,
          offset,
          min_score: minScore,
          seniority: seniority || null,
          is_compatible: onlyCompatible ? true : null,
        });
      }
      return api.listJobs({
        limit: activeTab === "kanban" ? 100 : limit,
        offset: activeTab === "kanban" ? 0 : offset,
        min_score: minScore,
        seniority: seniority || null,
        work_model: workModel || null,
        is_compatible: onlyCompatible ? true : null,
      });
    },
  });

  const statusMutation = useMutation({
    mutationFn: ({ jobId, status }: { jobId: string; status: ApplicationStatus }) =>
      api.updateJobStatus(jobId, status),
    onSuccess: (_data, variables) => {
      void queryClient.invalidateQueries({ queryKey: ["jobs"] });
      void queryClient.invalidateQueries({ queryKey: ["job-detail", variables.jobId] });
      void queryClient.invalidateQueries({ queryKey: ["observability"] });
    },
  });

  const deleteJobMutation = useMutation({
    mutationFn: (jobId: string) => api.deleteJob(jobId),
    onSuccess: (_data, jobId) => {
      if (selectedJobId === jobId) setSelectedJobId(null);
      void queryClient.invalidateQueries({ queryKey: ["jobs"] });
      void queryClient.invalidateQueries({ queryKey: ["observability"] });
    },
  });

  const deleteAllJobsMutation = useMutation({
    mutationFn: () => api.deleteAllJobs(),
    onSuccess: () => {
      setSelectedJobId(null);
      setOffset(0);
      void queryClient.invalidateQueries({ queryKey: ["jobs"] });
      void queryClient.invalidateQueries({ queryKey: ["observability"] });
    },
  });

  const deleteHuntMutation = useMutation({
    mutationFn: (runId: string) => api.deleteHunt(runId),
    onSuccess: (_data, runId) => {
      if (selectedRunId === runId) setSelectedRunId(null);
      void queryClient.invalidateQueries({ queryKey: ["hunts"] });
      void queryClient.invalidateQueries({ queryKey: ["observability"] });
    },
  });

  const deleteAllHuntsMutation = useMutation({
    mutationFn: () => api.deleteAllHunts(),
    onSuccess: () => {
      setSelectedRunId(null);
      void queryClient.invalidateQueries({ queryKey: ["hunts"] });
      void queryClient.invalidateQueries({ queryKey: ["observability"] });
    },
  });

  const filteredJobs = useMemo(() => {
    const items = jobsData?.items ?? [];
    const term = searchText.trim().toLowerCase();
    if (!term) return items;
    return items.filter(
      (j) =>
        j.title.toLowerCase().includes(term) ||
        j.company.toLowerCase().includes(term) ||
        j.url.toLowerCase().includes(term)
    );
  }, [jobsData?.items, searchText]);

  const handleUserNameChange = (value: string) => {
    setUserName(value);
    localStorage.setItem("jobhunter_user_name", value);
  };

  const handleStatusChange = (jobId: string, status: ApplicationStatus) => {
    statusMutation.mutate({ jobId, status });
  };

  const handleSelectRun = (runId: string) => {
    setSelectedRunId(runId);
    setActiveTab("live-hunt");
  };

  const headerMeta = PAGE_HEADERS[activeTab];

  return (
    <div className="flex h-screen overflow-hidden bg-black text-zinc-100">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onNewHunt={() => setActiveTab("live-hunt")}
        searchText={searchText}
        onSearchTextChange={setSearchText}
        recentHunts={huntsData?.items ?? []}
        selectedRunId={selectedRunId}
        onSelectRun={handleSelectRun}
        onDeleteRun={(runId) => deleteHuntMutation.mutate(runId)}
        onClearHunts={() => {
          if (window.confirm("Apagar todo o historico de buscas? (Suas vagas salvas permanecem.)")) {
            deleteAllHuntsMutation.mutate();
          }
        }}
        userName={userName}
      />

      <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
        {/* Topbar */}
        <header className="flex h-14 shrink-0 items-center justify-between border-b border-[#1c1c1c] bg-[#050505] px-6">
          <div className="flex items-center gap-3">
            <span className="text-sm font-semibold text-white">Job Hunter Pro</span>
            <span className="hidden rounded border border-[#242424] bg-[#121212] px-2 py-0.5 font-mono text-[10px] text-zinc-400 sm:inline-block">
              v{health?.version || "0.1.0"}
            </span>
          </div>

          <button
            type="button"
            onClick={() => {
              void queryClient.invalidateQueries();
            }}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#242424] bg-[#101010] px-3 py-1.5 text-xs text-zinc-300 transition hover:border-[#ff7300]/60 hover:text-white"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isJobsFetching ? "animate-spin text-[#ff7300]" : ""}`} />
            Atualizar
          </button>
        </header>

        {/* Main Scrollable Workspace */}
        <main className="flex-1 overflow-y-auto px-6 py-6">
          <div className="mx-auto max-w-6xl space-y-6">
            <HeroBanner
              eyebrow={headerMeta.eyebrow}
              title={headerMeta.title}
              subtitle={headerMeta.subtitle}
              health={health}
              isHealthError={isHealthError}
            />

            {activeTab === "radar" && (
              <JobRadarView
                jobs={filteredJobs}
                total={jobsData?.total ?? 0}
                isLoading={isJobsLoading}
                minScore={minScore}
                onMinScoreChange={(v) => {
                  setMinScore(v);
                  setOffset(0);
                }}
                seniority={seniority}
                onSeniorityChange={(v) => {
                  setSeniority(v);
                  setOffset(0);
                }}
                workModel={workModel}
                onWorkModelChange={(v) => {
                  setWorkModel(v);
                  setOffset(0);
                }}
                onlyCompatible={onlyCompatible}
                onOnlyCompatibleChange={(v) => {
                  setOnlyCompatible(v);
                  setOffset(0);
                }}
                regionalMatchOnly={regionalMatchOnly}
                onRegionalMatchOnlyChange={(v) => {
                  setRegionalMatchOnly(v);
                  setOffset(0);
                }}
                targetRegion={targetRegion}
                onTargetRegionChange={(v) => {
                  setTargetRegion(v);
                  setOffset(0);
                }}
                offset={offset}
                limit={limit}
                onOffsetChange={setOffset}
                onSelectJob={setSelectedJobId}
                onStatusChange={handleStatusChange}
                onDeleteJob={(jobId) => deleteJobMutation.mutate(jobId)}
                onClearAllJobs={() => {
                  if (window.confirm("Apagar TODAS as vagas coletadas do banco?")) {
                    deleteAllJobsMutation.mutate();
                  }
                }}
              />
            )}

            {activeTab === "kanban" && (
              <KanbanView
                jobs={filteredJobs}
                onSelectJob={setSelectedJobId}
                onStatusChange={handleStatusChange}
              />
            )}

            {activeTab === "live-hunt" && (
              <LiveHuntView
                selectedRunId={selectedRunId || huntsData?.items[0]?.run_id || null}
                onRunStarted={setSelectedRunId}
                onSelectJob={setSelectedJobId}
                defaultQueries={profileConfig?.default_search_queries ?? []}
                defaultRegions={profileConfig?.allowed_onsite_regions ?? []}
                defaultDisallowedSeniorities={profileConfig?.disallowed_seniorities ?? []}
                defaultMinScore={profileConfig?.min_notify_score ?? 75}
              />
            )}

            {activeTab === "observability" && (
              <ObservabilityView onSelectRun={handleSelectRun} />
            )}

            {activeTab === "profile" && (
              <ProfileView
                userName={userName}
                onUserNameChange={handleUserNameChange}
              />
            )}
          </div>
        </main>
      </div>

      <JobDetailDrawer
        jobId={selectedJobId}
        onClose={() => setSelectedJobId(null)}
        onStatusChange={handleStatusChange}
      />
    </div>
  );
}

export default App;
