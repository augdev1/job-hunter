import {
  Activity,
  Columns3,
  Plus,
  Radar,
  Radio,
  Search,
  Settings,
  Trash2,
  UserCog,
} from "lucide-react";
import type { HuntStatusResponse } from "../types/api";

export type NavTab = "radar" | "kanban" | "live-hunt" | "observability" | "profile";

interface SidebarProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  onNewHunt: () => void;
  searchText: string;
  onSearchTextChange: (value: string) => void;
  recentHunts: HuntStatusResponse[];
  selectedRunId: string | null;
  onSelectRun: (runId: string) => void;
  onDeleteRun: (runId: string) => void;
  onClearHunts: () => void;
  userName: string;
}

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: typeof Radar }> = [
  { id: "radar", label: "Radar de vagas", icon: Radar },
  { id: "kanban", label: "Kanban", icon: Columns3 },
  { id: "live-hunt", label: "Busca ao vivo", icon: Radio },
  { id: "observability", label: "Observabilidade", icon: Activity },
  { id: "profile", label: "Perfil & RAG", icon: UserCog },
];

export function Sidebar({
  activeTab,
  onSelectTab,
  onNewHunt,
  searchText,
  onSearchTextChange,
  recentHunts,
  selectedRunId,
  onSelectRun,
  onDeleteRun,
  onClearHunts,
  userName,
}: SidebarProps) {
  return (
    <aside className="flex h-screen w-64 shrink-0 flex-col border-r border-[#1f1f1f] bg-[#090909] select-none">
      {/* Brand header matching Nexo reference */}
      <div className="flex items-center justify-between px-4 py-4">
        <div className="flex items-center gap-2.5">
          <div className="flex items-center gap-[3px]" aria-hidden="true">
            <span className="h-4 w-[2.5px] -skew-x-18 rounded-xs bg-[#ff7300]" />
            <span className="h-4 w-[2.5px] -skew-x-18 rounded-xs bg-[#ff7300]/85" />
            <span className="h-4 w-[2.5px] -skew-x-18 rounded-xs bg-[#ff7300]/70" />
            <span className="h-4 w-[2.5px] -skew-x-18 rounded-xs bg-[#ff7300]/55" />
          </div>
          <span className="text-lg font-bold tracking-tight text-white">
            JobHunter
          </span>
        </div>
        <span className="rounded border border-[#262626] bg-[#141414] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#ff7300]">
          PRO
        </span>
      </div>

      {/* Primary orange CTA */}
      <div className="px-3 pb-3">
        <button
          type="button"
          onClick={onNewHunt}
          className="flex w-full cursor-pointer items-center justify-center gap-2 rounded-lg bg-[#ff7300] px-4 py-2.5 text-sm font-semibold text-black transition hover:bg-[#ff851f] active:scale-[0.99]"
        >
          <Plus className="h-4 w-4 stroke-[2.5]" />
          Nova busca
        </button>
      </div>

      {/* Quick filter input */}
      <div className="px-3 pb-4">
        <div className="relative">
          <Search className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-zinc-500" />
          <input
            type="text"
            value={searchText}
            onChange={(e) => onSearchTextChange(e.target.value)}
            placeholder="Filtrar vagas ou empresas..."
            className="w-full rounded-lg border border-[#222222] bg-[#0f0f0f] py-2 pr-3 pl-8 text-xs text-zinc-200 placeholder-zinc-500 outline-none transition focus:border-[#ff7300]/70"
          />
        </div>
      </div>

      {/* Navigation sections */}
      <nav className="flex-1 space-y-5 overflow-y-auto px-2 pb-4">
        <div>
          <p className="px-3 pb-2 font-mono text-[10px] font-semibold tracking-widest text-zinc-500 uppercase">
            Operacao
          </p>
          <ul className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => onSelectTab(item.id)}
                    className={`group relative flex w-full cursor-pointer items-center gap-2.5 rounded-lg px-3 py-2 text-left text-sm transition ${
                      isActive
                        ? "bg-[#171717] font-medium text-white"
                        : "text-zinc-400 hover:bg-[#121212] hover:text-zinc-200"
                    }`}
                  >
                    {isActive && (
                      <span className="absolute top-1.5 bottom-1.5 left-0 w-[3px] rounded-r bg-[#ff7300]" />
                    )}
                    <Icon
                      className={`h-4 w-4 ${
                        isActive ? "text-[#ff7300]" : "text-zinc-500 group-hover:text-zinc-300"
                      }`}
                    />
                    <span>{item.label}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        </div>

        {/* Recent Hunts History */}
        <div>
          <div className="flex items-center justify-between px-3 pb-2">
            <p className="font-mono text-[10px] font-semibold tracking-widest text-zinc-500 uppercase">
              Historico de buscas
            </p>
            {recentHunts.length > 0 && (
              <button
                type="button"
                onClick={onClearHunts}
                title="Apagar todo o historico de buscas"
                className="cursor-pointer font-mono text-[10px] text-zinc-500 transition hover:text-red-400"
              >
                Limpar
              </button>
            )}
          </div>
          {recentHunts.length === 0 ? (
            <p className="px-3 text-xs text-zinc-600">Nenhuma busca executada ainda.</p>
          ) : (
            <ul className="space-y-1">
              {recentHunts.slice(0, 10).map((run) => {
                const isSelected = activeTab === "live-hunt" && selectedRunId === run.run_id;
                const label = run.queries[0] || "Busca padrao";
                const dotColor =
                  run.status === "completed"
                    ? "bg-emerald-500"
                    : run.status === "failed"
                      ? "bg-red-500"
                      : "bg-[#ff7300] animate-pulse";
                return (
                  <li key={run.run_id} className="group relative flex items-center">
                    <button
                      type="button"
                      onClick={() => onSelectRun(run.run_id)}
                      className={`relative flex w-full cursor-pointer items-center justify-between gap-2 rounded-lg py-2 pr-7 pl-3 text-left text-xs transition ${
                        isSelected
                          ? "bg-[#171717] text-white"
                          : "text-zinc-400 hover:bg-[#121212] hover:text-zinc-200"
                      }`}
                      title={run.queries.join(" | ")}
                    >
                      {isSelected && (
                        <span className="absolute top-1.5 bottom-1.5 left-0 w-[3px] rounded-r bg-[#ff7300]" />
                      )}
                      <div className="flex min-w-0 items-center gap-2">
                        <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${dotColor}`} />
                        <span className="truncate">{label}</span>
                      </div>
                      <span className="shrink-0 font-mono text-[10px] text-zinc-500">
                        {run.approved_count}/{run.collected_count}
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteRun(run.run_id);
                      }}
                      title="Apagar esta busca do historico"
                      className="absolute right-1.5 cursor-pointer rounded p-1 text-zinc-600 opacity-0 transition group-hover:opacity-100 hover:text-red-400"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      </nav>

      {/* Bottom user profile strip */}
      <div className="flex items-center justify-between border-t border-[#1d1d1d] px-3 py-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border border-[#ff7300]/40 bg-[#1a120a] font-mono text-xs font-bold text-[#ff7300]">
            {userName.slice(0, 2).toUpperCase()}
          </div>
          <div className="min-w-0">
            <p className="truncate text-xs font-semibold text-zinc-100">{userName}</p>
            <p className="truncate font-mono text-[10px] text-zinc-500">AI Engineer RAG</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => onSelectTab("profile")}
          title="Configurar perfil e RAG"
          className="cursor-pointer rounded-md p-1.5 text-zinc-500 transition hover:bg-[#181818] hover:text-zinc-200"
        >
          <Settings className="h-4 w-4" />
        </button>
      </div>
    </aside>
  );
}
