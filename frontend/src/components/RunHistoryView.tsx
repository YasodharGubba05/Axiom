import { ArrowUpRight, Clock, History, RefreshCw } from 'lucide-react';
import type { RunSummaryItem } from '../types/agentops';
import { RunStatusBadge } from './StatusBadge';

interface RunHistoryViewProps {
  runs: RunSummaryItem[];
  loading: boolean;
  onOpenRun: (runId: string) => void;
  onRefresh: () => void;
}

export function RunHistoryView({ runs, loading, onOpenRun, onRefresh }: RunHistoryViewProps) {
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-white">Run History</h1>
          <p className="text-xs text-slate-400">
            Persisted SQLite workflow executions. Reopen any run to inspect its plan, timeline, and final output.
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-[#0f131c] px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      {runs.length === 0 ? (
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 bg-[#0f131c] py-16 text-center">
          <History className="mb-3 h-8 w-8 text-slate-600" />
          <p className="text-sm font-medium text-slate-300">No workflow runs recorded yet</p>
          <p className="mt-1 text-xs text-slate-500">
            Submit a task from the Dashboard to create your first persisted execution.
          </p>
        </div>
      ) : (
        <div className="overflow-hidden rounded-xl border border-slate-800/90 bg-[#0f131c]">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 bg-[#090b10] text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-3 font-medium">Run ID & Task</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Steps</th>
                  <th className="px-4 py-3 font-medium">Engine</th>
                  <th className="px-4 py-3 font-medium">Created</th>
                  <th className="px-4 py-3 text-right font-medium">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {runs.map((run) => (
                  <tr
                    key={run.id}
                    onClick={() => onOpenRun(run.id)}
                    className="cursor-pointer transition hover:bg-slate-800/40"
                  >
                    <td className="max-w-md px-4 py-3.5">
                      <div className="font-mono text-[11px] text-indigo-300">{run.id}</div>
                      <div className="mt-0.5 line-clamp-1 text-slate-200">{run.task}</div>
                    </td>
                    <td className="px-4 py-3.5">
                      <RunStatusBadge status={run.status} />
                    </td>
                    <td className="px-4 py-3.5 font-mono text-slate-300">
                      {run.completed_steps}/{run.step_count}
                      {run.failed_steps > 0 && (
                        <span className="ml-1.5 text-rose-400">({run.failed_steps} failed)</span>
                      )}
                    </td>
                    <td className="px-4 py-3.5">
                      <span className="rounded border border-slate-700 bg-slate-900 px-2 py-0.5 font-mono text-[11px] text-slate-300">
                        {run.llm_mode}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-slate-400">
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {new Date(run.created_at).toLocaleString()}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          onOpenRun(run.id);
                        }}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs font-medium text-slate-200 hover:border-indigo-500/50 hover:text-white"
                      >
                        Inspect
                        <ArrowUpRight className="h-3.5 w-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
