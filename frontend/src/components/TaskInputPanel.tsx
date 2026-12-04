import { useState } from 'react';
import { Loader2, Play, RotateCcw, Sparkles } from 'lucide-react';

interface TaskInputPanelProps {
  onSubmitTask: (task: string, simulateTransientFailure: boolean) => Promise<void>;
  onResetRun: () => void;
  hasActiveRun: boolean;
  isSubmitting: boolean;
}

const EXAMPLE_TASKS: { label: string; tag: string; prompt: string }[] = [
  {
    label: 'Acme Corp Issue Summary',
    tag: 'Read-only',
    prompt:
      'Find the customer Acme Corp, check their recent support issues, and prepare a follow-up summary.',
  },
  {
    label: 'Acme P1 + SLA + Follow-Up Task',
    tag: 'Human Approval',
    prompt:
      'Find customer Acme Corp, review their recent support issues and our SSO & SLA escalation playbooks, and create a follow-up task.',
  },
  {
    label: 'Helios Fintech Renewal Risk',
    tag: 'Billing & SLA',
    prompt:
      'Look up Helios Fintech in CRM, check our billing adjustment & webhook SLA policies, and create an urgent follow-up task.',
  },
  {
    label: 'Unknown Account (Failure Test)',
    tag: 'Critical Halt',
    prompt:
      'Find customer Unknown Widgets Inc, check SLA escalation policies, and create a follow-up task.',
  },
];

export function TaskInputPanel({
  onSubmitTask,
  onResetRun,
  hasActiveRun,
  isSubmitting,
}: TaskInputPanelProps) {
  const [task, setTask] = useState(EXAMPLE_TASKS[1].prompt);
  const [simulateRetry, setSimulateRetry] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!task.trim() || isSubmitting) return;
    await onSubmitTask(task.trim(), simulateRetry);
  };

  return (
    <section className="rounded-xl border border-slate-800/90 bg-[#0f131c] p-5 shadow-sm">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-white">Task Input</h2>
          <p className="text-xs text-slate-400">
            Describe a business workflow in natural language. The agent will generate an approval-ready plan.
          </p>
        </div>
        {hasActiveRun && (
          <button
            type="button"
            onClick={onResetRun}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/70 px-2.5 py-1.5 text-xs font-medium text-slate-300 transition hover:bg-slate-800 hover:text-white"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            New Workflow
          </button>
        )}
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        <textarea
          value={task}
          onChange={(e) => setTask(e.target.value)}
          onKeyDown={(e) => {
            if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
              e.preventDefault();
              handleSubmit(e);
            }
          }}
          rows={3}
          placeholder="e.g., Find the customer Acme Corp, check their recent support issues, and prepare a follow-up summary."
          className="w-full rounded-lg border border-slate-800 bg-[#090b10] px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 transition focus:border-indigo-500/70 focus:outline-none focus:ring-1 focus:ring-indigo-500/40"
        />

        {/* Example presets */}
        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-400">
            <Sparkles className="h-3 w-3 text-indigo-400" />
            Examples:
          </span>
          {EXAMPLE_TASKS.map((ex) => (
            <button
              key={ex.label}
              type="button"
              onClick={() => setTask(ex.prompt)}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-800 bg-slate-900/70 px-2.5 py-1 text-xs text-slate-300 transition hover:border-slate-700 hover:bg-slate-800 hover:text-white"
            >
              <span>{ex.label}</span>
              <span className="rounded bg-slate-800 px-1 py-0.5 text-[10px] text-slate-400">
                {ex.tag}
              </span>
            </button>
          ))}
        </div>

        {/* Footer controls */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-slate-400 select-none">
            <input
              type="checkbox"
              checked={simulateRetry}
              onChange={(e) => setSimulateRetry(e.target.checked)}
              className="h-3.5 w-3.5 rounded border-slate-700 bg-slate-900 text-indigo-500 focus:ring-indigo-500/40"
            />
            <span>Simulate transient CRM failure on attempt 1 (demo automatic retry)</span>
          </label>

          <button
            type="submit"
            disabled={isSubmitting || task.trim().length < 4}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isSubmitting ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                Generating Plan...
              </>
            ) : (
              <>
                <Play className="h-3.5 w-3.5" />
                Generate Execution Plan
              </>
            )}
          </button>
        </div>
      </form>
    </section>
  );
}
