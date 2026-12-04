import { CheckCircle2, ClipboardList, ShieldAlert, Wrench } from 'lucide-react';
import type { CreatedTaskRecord, ToolStatusInfo } from '../types/agentops';
import { ToolBadge } from './StatusBadge';

interface ToolsViewProps {
  tools: ToolStatusInfo[];
  tasks: CreatedTaskRecord[];
}

export function ToolsView({ tools, tasks }: ToolsViewProps) {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-lg font-semibold text-white">Tool Registry & Telemetry</h1>
        <p className="text-xs text-slate-400">
          Modular mock business tools with Pydantic input schemas, invocation metrics, and approval policies.
        </p>
      </div>

      {/* Tool Cards */}
      <div className="grid gap-4 lg:grid-cols-3">
        {tools.map((tool) => (
          <div
            key={tool.name}
            className="flex flex-col justify-between rounded-xl border border-slate-800/90 bg-[#0f131c] p-5"
          >
            <div>
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-700 bg-slate-900 text-slate-300">
                    <Wrench className="h-4 w-4" />
                  </div>
                  <div>
                    <h2 className="text-sm font-semibold text-white">{tool.display_name}</h2>
                    <span className="font-mono text-[11px] text-slate-400">{tool.name}</span>
                  </div>
                </div>
                <span
                  className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-medium ${
                    tool.status === 'healthy'
                      ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                      : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
                  }`}
                >
                  <CheckCircle2 className="h-3 w-3" />
                  {tool.status}
                </span>
              </div>

              <p className="mt-3 text-xs leading-relaxed text-slate-300">{tool.description}</p>

              <div className="mt-3 flex flex-wrap gap-2">
                <ToolBadge name={tool.name} />
                {tool.requires_approval ? (
                  <span className="inline-flex items-center gap-1 rounded-md border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-300">
                    <ShieldAlert className="h-3 w-3" />
                    Requires Human Approval
                  </span>
                ) : (
                  <span className="rounded-md border border-slate-700 bg-slate-800/80 px-2 py-0.5 text-[11px] text-slate-300">
                    Read-Only
                  </span>
                )}
              </div>
            </div>

            <div className="mt-4 space-y-3 border-t border-slate-800/80 pt-3">
              <div className="grid grid-cols-3 gap-2 text-center">
                <div className="rounded-lg bg-[#090b10] p-2">
                  <div className="font-mono text-sm font-semibold text-white">
                    {tool.total_calls}
                  </div>
                  <div className="text-[10px] text-slate-400">Calls</div>
                </div>
                <div className="rounded-lg bg-[#090b10] p-2">
                  <div className="font-mono text-sm font-semibold text-rose-300">
                    {tool.failed_calls}
                  </div>
                  <div className="text-[10px] text-slate-400">Errors</div>
                </div>
                <div className="rounded-lg bg-[#090b10] p-2">
                  <div className="font-mono text-sm font-semibold text-indigo-300">
                    {tool.avg_latency_ms}ms
                  </div>
                  <div className="text-[10px] text-slate-400">Avg Latency</div>
                </div>
              </div>

              <details className="rounded-lg border border-slate-800/80 bg-[#090b10]">
                <summary className="cursor-pointer px-3 py-2 text-[11px] font-medium text-slate-400 hover:text-slate-200">
                  Input JSON Schema
                </summary>
                <pre className="max-h-48 overflow-auto border-t border-slate-800/80 p-3 font-mono text-[10px] text-slate-300">
                  {JSON.stringify(tool.input_schema, null, 2)}
                </pre>
              </details>
            </div>
          </div>
        ))}
      </div>

      {/* Created Tasks Queue */}
      <div className="rounded-xl border border-slate-800/90 bg-[#0f131c] p-5">
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <ClipboardList className="h-4 w-4 text-amber-400" />
            <h2 className="text-sm font-semibold text-white">
              Persisted Follow-Up Tasks ({tasks.length})
            </h2>
          </div>
          <span className="text-[11px] text-slate-400">Created via Task Creator tool</span>
        </div>

        {tasks.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-800 bg-[#090b10] py-8 text-center text-xs text-slate-500">
            No follow-up tasks created yet. Run a workflow that includes task creation and approve the action.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-[11px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="py-2.5 pr-4 font-medium">Task ID</th>
                  <th className="py-2.5 pr-4 font-medium">Title</th>
                  <th className="py-2.5 pr-4 font-medium">Customer</th>
                  <th className="py-2.5 pr-4 font-medium">Priority</th>
                  <th className="py-2.5 pr-4 font-medium">Assignee</th>
                  <th className="py-2.5 font-medium">Due Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {tasks.map((task) => (
                  <tr key={task.task_id}>
                    <td className="py-2.5 pr-4 font-mono text-amber-300">{task.task_id}</td>
                    <td className="py-2.5 pr-4 font-medium text-slate-200">{task.title}</td>
                    <td className="py-2.5 pr-4 text-slate-300">{task.customer_name || '—'}</td>
                    <td className="py-2.5 pr-4">
                      <span className="rounded border border-slate-700 bg-slate-900 px-2 py-0.5 font-mono text-[10px] uppercase text-slate-300">
                        {task.priority}
                      </span>
                    </td>
                    <td className="py-2.5 pr-4 text-slate-300">{task.assignee}</td>
                    <td className="py-2.5 font-mono text-slate-400">{task.due_date || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
