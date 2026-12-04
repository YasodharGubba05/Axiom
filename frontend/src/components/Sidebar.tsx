import {
  Activity,
  Cpu,
  History,
  LayoutDashboard,
  Wrench,
} from 'lucide-react';
import type { HealthResponse, ToolStatusInfo } from '../types/agentops';

export type NavTab = 'dashboard' | 'history' | 'tools';

interface SidebarProps {
  activeTab: NavTab;
  onSelectTab: (tab: NavTab) => void;
  health: HealthResponse | null;
  tools: ToolStatusInfo[];
  runCount: number;
}

export function Sidebar({ activeTab, onSelectTab, health, tools, runCount }: SidebarProps) {
  const navItems: { id: NavTab; label: string; icon: JSX.Element; badge?: string | number }[] = [
    {
      id: 'dashboard',
      label: 'Dashboard',
      icon: <LayoutDashboard className="h-4 w-4" />,
    },
    {
      id: 'history',
      label: 'Run History',
      icon: <History className="h-4 w-4" />,
      badge: runCount > 0 ? runCount : undefined,
    },
    {
      id: 'tools',
      label: 'Tools',
      icon: <Wrench className="h-4 w-4" />,
      badge: tools.length || undefined,
    },
  ];

  return (
    <aside className="flex w-full flex-col border-b border-slate-800/80 bg-[#0d1017] lg:h-screen lg:w-64 lg:shrink-0 lg:border-b-0 lg:border-r lg:sticky lg:top-0">
      {/* Brand */}
      <div className="flex items-center justify-between border-b border-slate-800/80 px-5 py-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-indigo-500/40 bg-indigo-500/15 text-indigo-400">
            <Activity className="h-4 w-4" />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-tight text-white">AgentOps Lite</div>
            <div className="text-[11px] text-slate-400">Workflow & Tool Monitor</div>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex gap-1 p-3 lg:flex-col">
        {navItems.map((item) => {
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              className={`flex flex-1 items-center justify-between rounded-lg px-3 py-2 text-sm font-medium transition-colors lg:flex-none ${
                isActive
                  ? 'bg-indigo-500/15 text-indigo-300 border border-indigo-500/30'
                  : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200 border border-transparent'
              }`}
            >
              <span className="flex items-center gap-2.5">
                {item.icon}
                {item.label}
              </span>
              {item.badge !== undefined && (
                <span className="rounded-md bg-slate-800 px-1.5 py-0.5 font-mono text-[11px] text-slate-300">
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* Tool Status Indicators */}
      <div className="hidden flex-1 flex-col justify-end gap-4 p-4 lg:flex">
        <div className="rounded-xl border border-slate-800/80 bg-[#090b10] p-3.5">
          <div className="mb-2.5 flex items-center justify-between">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Tool Status
            </span>
            <span className="text-[11px] text-slate-500">{tools.length} active</span>
          </div>
          <div className="space-y-2">
            {tools.map((tool) => (
              <div
                key={tool.name}
                className="flex items-center justify-between rounded-lg px-2 py-1.5 text-xs bg-slate-900/60 border border-slate-800/60"
              >
                <div className="flex items-center gap-2 min-w-0">
                  <span
                    className={`h-2 w-2 shrink-0 rounded-full ${
                      tool.status === 'healthy' ? 'bg-emerald-400' : 'bg-amber-400'
                    }`}
                  />
                  <span className="truncate text-slate-200">{tool.display_name}</span>
                </div>
                <span className="font-mono text-[11px] text-slate-400">{tool.total_calls}x</span>
              </div>
            ))}
          </div>
        </div>

        {/* Engine Status */}
        <div className="rounded-xl border border-slate-800/80 bg-[#090b10] p-3.5">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-200">
            <Cpu className="h-3.5 w-3.5 text-indigo-400" />
            <span>
              {health?.llm_mode === 'openai' ? 'Live LLM Mode' : 'Local Engine Mode'}
            </span>
          </div>
          <div className="mt-1 truncate font-mono text-[11px] text-slate-400">
            {health ? health.llm_model : 'Connecting...'}
          </div>
          <div className="mt-2 flex items-center gap-2 text-[11px] text-slate-400">
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                health?.database_connected ? 'bg-emerald-400' : 'bg-rose-400'
              }`}
            />
            <span>SQLite {health?.database_connected ? 'Connected' : 'Disconnected'}</span>
          </div>
        </div>
      </div>
    </aside>
  );
}
