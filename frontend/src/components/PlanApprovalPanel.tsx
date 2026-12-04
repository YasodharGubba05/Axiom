import { Check, ChevronDown, ChevronUp, ShieldCheck, X } from 'lucide-react';
import { useState } from 'react';
import type { RunRecord } from '../types/agentops';
import { RunStatusBadge, ToolBadge } from './StatusBadge';

interface PlanApprovalPanelProps {
  run: RunRecord;
  onApprovePlan: () => Promise<void>;
  onRejectPlan: () => Promise<void>;
  isActing: boolean;
}

export function PlanApprovalPanel({
  run,
  onApprovePlan,
  onRejectPlan,
  isActing,
}: PlanApprovalPanelProps) {
  const isAwaiting = run.status === 'awaiting_plan_approval';
  const [collapsed, setCollapsed] = useState(false);

  if (!run.plan) return null;

  return (
    <section
      className={`rounded-xl border bg-[#0f131c] p-5 transition ${
        isAwaiting
          ? 'border-amber-500/40 shadow-[0_0_24px_-10px_rgba(245,158,11,0.35)]'
          : 'border-slate-800/90'
      }`}
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2.5">
            <h2 className="text-sm font-semibold text-white">Execution Plan</h2>
            <RunStatusBadge status={run.status} />
            <span className="font-mono text-[11px] text-slate-500">{run.id}</span>
          </div>
          <p className="text-xs text-slate-300">{run.plan.goal_summary}</p>
          <p className="text-[11px] text-slate-400">{run.plan.reasoning}</p>
        </div>

        <div className="flex items-center gap-2">
          {!isAwaiting && (
            <button
              type="button"
              onClick={() => setCollapsed((prev) => !prev)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
            >
              {collapsed ? (
                <>
                  <ChevronDown className="h-3.5 w-3.5" />
                  Show Plan ({run.plan.steps.length} steps)
                </>
              ) : (
                <>
                  <ChevronUp className="h-3.5 w-3.5" />
                  Collapse Plan
                </>
              )}
            </button>
          )}
        </div>
      </div>

      {!collapsed && (
        <div className="mt-4 space-y-2.5">
          {run.plan.steps.map((step) => (
            <div
              key={step.step_number}
              className="rounded-lg border border-slate-800/90 bg-[#090b10] p-3.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <span className="flex h-5 w-5 items-center justify-center rounded-full bg-slate-800 font-mono text-[11px] font-semibold text-slate-200">
                    {step.step_number}
                  </span>
                  <span className="text-xs font-semibold text-slate-100">{step.title}</span>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <ToolBadge name={step.tool_name} />
                  {step.is_critical && (
                    <span className="rounded border border-slate-700 bg-slate-800/80 px-1.5 py-0.5 text-[10px] font-medium text-slate-300">
                      Critical
                    </span>
                  )}
                  {step.requires_approval && (
                    <span className="inline-flex items-center gap-1 rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 text-[10px] font-medium text-amber-300">
                      <ShieldCheck className="h-3 w-3" />
                      Write Gate
                    </span>
                  )}
                </div>
              </div>

              <p className="mt-2 text-xs leading-relaxed text-slate-400">{step.description}</p>
              <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-400">
                <span>
                  <strong className="font-medium text-slate-300">Expected output:</strong>{' '}
                  {step.expected_output}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}

      {isAwaiting && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-800/80 pt-4">
          <span className="text-xs text-amber-200/90">
            Review the planned steps and required tools before authorizing execution.
          </span>
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              disabled={isActing}
              onClick={onRejectPlan}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-medium text-slate-300 transition hover:border-rose-500/50 hover:bg-rose-500/10 hover:text-rose-200 disabled:opacity-50"
            >
              <X className="h-3.5 w-3.5" />
              Reject Plan
            </button>
            <button
              type="button"
              disabled={isActing}
              onClick={onApprovePlan}
              className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
            >
              <Check className="h-3.5 w-3.5" />
              Approve & Start Execution
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
