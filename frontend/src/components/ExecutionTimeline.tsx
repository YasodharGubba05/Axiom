import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Check,
  ChevronDown,
  ChevronRight,
  RefreshCw,
  ShieldAlert,
  X,
} from 'lucide-react';
import type { RunRecord, StepRecord } from '../types/agentops';
import { StepStatusBadge, ToolBadge } from './StatusBadge';

interface ExecutionTimelineProps {
  run: RunRecord;
  onApproveAction: (stepId: string, modifiedArgs?: Record<string, unknown>) => Promise<void>;
  onRejectAction: (stepId: string, reason: string) => Promise<void>;
  isActing: boolean;
}

function StepJsonBlock({ label, data }: { label: string; data: unknown }) {
  const [open, setOpen] = useState(true);
  if (data === null || data === undefined) return null;

  return (
    <div className="rounded-lg border border-slate-800/80 bg-[#07090e]">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between px-3 py-1.5 text-[11px] font-medium text-slate-400 hover:text-slate-200"
      >
        <span>{label}</span>
        {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
      </button>
      {open && (
        <pre className="max-h-56 overflow-auto border-t border-slate-800/70 p-3 font-mono text-[11px] leading-relaxed text-slate-300">
          {JSON.stringify(data, null, 2)}
        </pre>
      )}
    </div>
  );
}

function ActionApprovalGate({
  step,
  onApprove,
  onReject,
  isActing,
}: {
  step: StepRecord;
  onApprove: (stepId: string, modifiedArgs?: Record<string, unknown>) => Promise<void>;
  onReject: (stepId: string, reason: string) => Promise<void>;
  isActing: boolean;
}) {
  const [title, setTitle] = useState(String(step.input_args.title ?? ''));
  const [priority, setPriority] = useState(String(step.input_args.priority ?? 'high'));
  const [assignee, setAssignee] = useState(String(step.input_args.assignee ?? ''));
  const [description, setDescription] = useState(String(step.input_args.description ?? ''));

  useEffect(() => {
    setTitle(String(step.input_args.title ?? ''));
    setPriority(String(step.input_args.priority ?? 'high'));
    setAssignee(String(step.input_args.assignee ?? ''));
    setDescription(String(step.input_args.description ?? ''));
  }, [step.id, step.input_args]);

  const handleApprove = () => {
    onApprove(step.id, {
      ...step.input_args,
      title,
      priority,
      assignee,
      description,
    });
  };

  return (
    <div className="mt-3 rounded-lg border border-amber-500/40 bg-amber-500/5 p-4">
      <div className="flex items-start gap-2.5">
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
        <div className="flex-1 space-y-3">
          <div>
            <h4 className="text-xs font-semibold text-amber-200">
              Human Approval Required Before Data Modification
            </h4>
            <p className="mt-0.5 text-[11px] text-amber-200/80">
              <span className="font-mono">{step.tool_name}</span> will create a persistent task record.
              Verify or adjust the parameters below before authorizing execution.
            </p>
          </div>

          <div className="grid gap-2.5 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Title</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full rounded-md border border-slate-700 bg-[#090b10] px-2.5 py-1.5 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Priority</label>
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="w-full rounded-md border border-slate-700 bg-[#090b10] px-2.5 py-1.5 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
              >
                <option value="low">low</option>
                <option value="medium">medium</option>
                <option value="high">high</option>
                <option value="urgent">urgent</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-[11px] font-medium text-slate-300">Assignee</label>
              <input
                type="text"
                value={assignee}
                onChange={(e) => setAssignee(e.target.value)}
                className="w-full rounded-md border border-slate-700 bg-[#090b10] px-2.5 py-1.5 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1 block text-[11px] font-medium text-slate-300">
                Description
              </label>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                className="w-full rounded-md border border-slate-700 bg-[#090b10] px-2.5 py-1.5 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex flex-wrap justify-end gap-2 pt-1">
            <button
              type="button"
              disabled={isActing}
              onClick={() => onReject(step.id, 'Declined by operator at approval gate.')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-300 hover:border-rose-500/50 hover:bg-rose-500/10 hover:text-rose-200 disabled:opacity-50"
            >
              <X className="h-3.5 w-3.5" />
              Reject Action
            </button>
            <button
              type="button"
              disabled={isActing}
              onClick={handleApprove}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
            >
              <Check className="h-3.5 w-3.5" />
              Approve & Execute Tool
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export function ExecutionTimeline({
  run,
  onApproveAction,
  onRejectAction,
  isActing,
}: ExecutionTimelineProps) {
  if (!run.steps.length) return null;

  const total = run.steps.length;
  const doneCount = run.steps.filter((s) => s.status === 'completed').length;
  const progressPct = Math.round((doneCount / total) * 100);

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0f131c] p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-white">Live Execution Timeline</h2>
          <p className="text-xs text-slate-400">
            Step-by-step tool invocation trace, retries, and approval checkpoints
          </p>
        </div>

        <div className="flex items-center gap-3">
          <div className="text-xs font-mono text-slate-300">
            {doneCount}/{total} completed
          </div>
          <div className="h-2 w-28 overflow-hidden rounded-full bg-slate-800">
            <div
              className={`h-full transition-all duration-300 ${
                run.status === 'failed' ? 'bg-rose-500' : 'bg-indigo-500'
              }`}
              style={{ width: `${progressPct}%` }}
            />
          </div>
        </div>
      </div>

      <div className="relative space-y-4 pl-5 before:absolute before:bottom-3 before:left-[9px] before:top-3 before:w-px before:bg-slate-800">
        {run.steps.map((step) => {
          const dotColor =
            step.status === 'completed'
              ? 'bg-emerald-400 ring-emerald-400/20'
              : step.status === 'running'
              ? 'bg-blue-400 ring-blue-400/25 animate-pulse'
              : step.status === 'awaiting_approval'
              ? 'bg-amber-400 ring-amber-400/25'
              : step.status === 'failed'
              ? 'bg-rose-400 ring-rose-400/25'
              : 'bg-slate-600 ring-slate-700/30';

          return (
            <div key={step.id} className="relative">
              <span
                className={`absolute -left-5 top-4 h-3 w-3 rounded-full ring-4 ${dotColor}`}
              />

              <div
                className={`rounded-xl border p-4 transition ${
                  step.status === 'running'
                    ? 'border-indigo-500/50 bg-[#0b0e16] animate-pulse-border'
                    : step.status === 'awaiting_approval'
                    ? 'border-amber-500/40 bg-[#0b0e16]'
                    : step.status === 'failed'
                    ? 'border-rose-500/35 bg-[#120d12]'
                    : 'border-slate-800/80 bg-[#090b10]'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[11px] text-slate-500">
                      STEP {step.step_number}
                    </span>
                    <h3 className="text-xs font-semibold text-white">{step.title}</h3>
                    <ToolBadge name={step.tool_name} />
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {step.retry_count > 0 && (
                      <span className="inline-flex items-center gap-1 rounded-md border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 font-mono text-[11px] text-amber-300">
                        <RefreshCw className="h-3 w-3" />
                        Retried {step.retry_count}x
                      </span>
                    )}
                    {step.duration_ms !== null && (
                      <span className="font-mono text-[11px] text-slate-400">
                        {step.duration_ms}ms
                      </span>
                    )}
                    <StepStatusBadge status={step.status} />
                  </div>
                </div>

                {step.error && (
                  <div className="mt-3 flex items-start gap-2 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-200">
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-400" />
                    <span>{step.error}</span>
                  </div>
                )}

                {step.status === 'awaiting_approval' && (
                  <ActionApprovalGate
                    step={step}
                    onApprove={onApproveAction}
                    onReject={onRejectAction}
                    isActing={isActing}
                  />
                )}

                <div className="mt-3 grid gap-3 lg:grid-cols-2">
                  <StepJsonBlock label="Tool Input" data={step.input_args} />
                  {step.output_data && <StepJsonBlock label="Tool Output" data={step.output_data} />}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
