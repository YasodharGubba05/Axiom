import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Loader2,
  ShieldAlert,
  SkipForward,
  XCircle,
} from 'lucide-react';
import type { RunStatus, StepStatus, ToolName } from '../types/agentops';

export function RunStatusBadge({ status }: { status: RunStatus }) {
  const styles: Record<RunStatus, { bg: string; label: string; icon: JSX.Element }> = {
    planning: {
      bg: 'bg-indigo-500/10 text-indigo-300 border-indigo-500/30',
      label: 'Planning',
      icon: <Loader2 className="h-3.5 w-3.5 animate-spin" />,
    },
    awaiting_plan_approval: {
      bg: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
      label: 'Awaiting Plan Approval',
      icon: <ShieldAlert className="h-3.5 w-3.5" />,
    },
    running: {
      bg: 'bg-blue-500/10 text-blue-300 border-blue-500/30',
      label: 'Running',
      icon: <Loader2 className="h-3.5 w-3.5 animate-spin" />,
    },
    awaiting_action_approval: {
      bg: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
      label: 'Approval Required',
      icon: <ShieldAlert className="h-3.5 w-3.5" />,
    },
    completed: {
      bg: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
      label: 'Completed',
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
    },
    failed: {
      bg: 'bg-rose-500/10 text-rose-300 border-rose-500/30',
      label: 'Failed',
      icon: <XCircle className="h-3.5 w-3.5" />,
    },
    cancelled: {
      bg: 'bg-slate-500/10 text-slate-300 border-slate-500/30',
      label: 'Cancelled',
      icon: <AlertCircle className="h-3.5 w-3.5" />,
    },
  };

  const cfg = styles[status];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cfg.bg}`}
    >
      {cfg.icon}
      {cfg.label}
    </span>
  );
}

export function StepStatusBadge({ status }: { status: StepStatus }) {
  const styles: Record<StepStatus, { bg: string; label: string; icon: JSX.Element }> = {
    pending: {
      bg: 'bg-slate-800/80 text-slate-300 border-slate-700',
      label: 'Pending',
      icon: <Clock className="h-3.5 w-3.5 text-slate-400" />,
    },
    running: {
      bg: 'bg-blue-500/15 text-blue-300 border-blue-500/30',
      label: 'Running',
      icon: <Loader2 className="h-3.5 w-3.5 animate-spin" />,
    },
    awaiting_approval: {
      bg: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
      label: 'Awaiting Approval',
      icon: <ShieldAlert className="h-3.5 w-3.5" />,
    },
    completed: {
      bg: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
      label: 'Completed',
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
    },
    failed: {
      bg: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
      label: 'Failed',
      icon: <XCircle className="h-3.5 w-3.5" />,
    },
    skipped: {
      bg: 'bg-slate-800/50 text-slate-400 border-slate-700/60',
      label: 'Skipped',
      icon: <SkipForward className="h-3.5 w-3.5" />,
    },
  };

  const cfg = styles[status];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cfg.bg}`}
    >
      {cfg.icon}
      {cfg.label}
    </span>
  );
}

export function ToolBadge({ name }: { name: ToolName }) {
  const labels: Record<ToolName, { label: string; color: string }> = {
    crm_lookup: {
      label: 'CRM Lookup',
      color: 'bg-cyan-500/10 text-cyan-300 border-cyan-500/25',
    },
    doc_search: {
      label: 'Document Search',
      color: 'bg-violet-500/10 text-violet-300 border-violet-500/25',
    },
    task_creator: {
      label: 'Task Creator',
      color: 'bg-amber-500/10 text-amber-300 border-amber-500/25',
    },
  };

  const cfg = labels[name];
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 font-mono text-[11px] font-medium ${cfg.color}`}
    >
      {cfg.label}
    </span>
  );
}
