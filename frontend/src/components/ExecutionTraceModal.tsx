import { useEffect, useState } from 'react';
import { Check, Copy, Loader2, Terminal, X } from 'lucide-react';
import { api } from '../api/client';
import type { ExecutionTraceResponse } from '../types/agentops';
import { RunStatusBadge, StepStatusBadge } from './StatusBadge';

interface ExecutionTraceModalProps {
  runId: string;
  onClose: () => void;
}

export function ExecutionTraceModal({ runId, onClose }: ExecutionTraceModalProps) {
  const [trace, setTrace] = useState<ExecutionTraceResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<'events' | 'json'>('events');
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .getTrace(runId)
      .then((res) => {
        if (active) {
          setTrace(res);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : 'Failed to load trace');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [runId]);

  const copyJson = async () => {
    if (!trace) return;
    await navigator.clipboard.writeText(JSON.stringify(trace, null, 2));
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="flex max-h-[88vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-800 bg-[#0d1017] shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-3">
            <Terminal className="h-4 w-4 text-indigo-400" />
            <div>
              <h3 className="text-sm font-semibold text-white">Full Execution Trace</h3>
              <p className="font-mono text-[11px] text-slate-400">{runId}</p>
            </div>
            {trace && <RunStatusBadge status={trace.run.status} />}
          </div>
          <div className="flex items-center gap-2">
            {trace && (
              <button
                type="button"
                onClick={copyJson}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-300 hover:bg-slate-800"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? 'Copied' : 'Copy JSON'}
              </button>
            )}
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Sub-nav */}
        <div className="flex items-center gap-1 border-b border-slate-800 px-5 py-2">
          <button
            type="button"
            onClick={() => setTab('events')}
            className={`rounded-md px-3 py-1 text-xs font-medium transition ${
              tab === 'events'
                ? 'bg-indigo-500/15 text-indigo-300'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Attempt & Event Log
          </button>
          <button
            type="button"
            onClick={() => setTab('json')}
            className={`rounded-md px-3 py-1 text-xs font-medium transition ${
              tab === 'json'
                ? 'bg-indigo-500/15 text-indigo-300'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            Raw Trace JSON
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-5">
          {loading ? (
            <div className="flex items-center justify-center py-12 text-xs text-slate-400">
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Loading trace from SQLite...
            </div>
          ) : error ? (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-200">
              {error}
            </div>
          ) : trace && tab === 'events' ? (
            <div className="space-y-6">
              {/* LLM Request Telemetry */}
              <div>
                <h4 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  LLM Request Observability
                </h4>
                {trace.events.filter((event) => event.event_type === 'llm_request').length > 0 ? (
                  <div className="space-y-2">
                    {trace.events
                      .filter((event) => event.event_type === 'llm_request')
                      .map((event) => (
                        <div
                          key={event.id}
                          className="grid gap-2 rounded-lg border border-slate-800 bg-[#090b10] px-3 py-2.5 text-[11px] sm:grid-cols-5"
                        >
                          <div>
                            <span className="block text-slate-500">Provider</span>
                            <span className="font-medium text-slate-200">
                              {String(event.payload.provider ?? 'Unknown')}
                            </span>
                          </div>
                          <div>
                            <span className="block text-slate-500">Model</span>
                            <span className="font-mono text-slate-300">
                              {String(event.payload.model ?? 'Unknown')}
                            </span>
                          </div>
                          <div>
                            <span className="block text-slate-500">Request status</span>
                            <span className="text-slate-200">
                              {String(event.payload.status ?? 'Unknown')}
                            </span>
                          </div>
                          <div>
                            <span className="block text-slate-500">Latency</span>
                            <span className="font-mono text-slate-300">
                              {String(event.payload.latency_ms ?? '—')}ms
                            </span>
                          </div>
                          <div>
                            <span className="block text-slate-500">Secondary fallback</span>
                            <span
                              className={
                                event.payload.fallback_used === true
                                  ? 'text-amber-300'
                                  : 'text-slate-300'
                              }
                            >
                              {event.payload.fallback_used === true ? 'Used' : 'Not used'}
                            </span>
                          </div>
                          <p className="text-slate-500 sm:col-span-5">{event.message}</p>
                        </div>
                      ))}
                  </div>
                ) : (
                  <p className="rounded-lg border border-slate-800 bg-[#090b10] px-3 py-2.5 text-[11px] text-slate-500">
                    No LLM request telemetry recorded for this run.
                  </p>
                )}
              </div>

              {/* Step Attempts Breakdown */}
              <div>
                <h4 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Step Attempt Telemetry
                </h4>
                <div className="space-y-2.5">
                  {trace.run.steps.map((step) => (
                    <div
                      key={step.id}
                      className="rounded-lg border border-slate-800 bg-[#090b10] p-3.5"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-xs text-slate-400">#{step.step_number}</span>
                          <span className="text-xs font-medium text-white">{step.title}</span>
                          <span className="font-mono text-[11px] text-indigo-300">
                            ({step.tool_name})
                          </span>
                        </div>
                        <StepStatusBadge status={step.status} />
                      </div>

                      {step.attempts.length > 0 ? (
                        <div className="mt-2.5 space-y-1.5 border-t border-slate-800/80 pt-2.5">
                          {step.attempts.map((att) => (
                            <div
                              key={att.attempt_number}
                              className="flex flex-wrap items-center justify-between gap-2 rounded bg-slate-900/70 px-2.5 py-1.5 font-mono text-[11px]"
                            >
                              <div className="flex items-center gap-2">
                                <span
                                  className={
                                    att.status === 'success' ? 'text-emerald-400' : 'text-rose-400'
                                  }
                                >
                                  Attempt {att.attempt_number}: {att.status.toUpperCase()}
                                </span>
                                {att.error && (
                                  <span className="text-rose-300">— {att.error}</span>
                                )}
                              </div>
                              <span className="text-slate-400">{att.duration_ms}ms</span>
                            </div>
                          ))}
                        </div>
                      ) : (
                        <p className="mt-2 text-[11px] text-slate-500">
                          No tool attempt executed ({step.status}).
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Chronological Events */}
              <div>
                <h4 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Chronological Orchestrator Events ({trace.events.length})
                </h4>
                <div className="space-y-1.5">
                  {trace.events.map((ev, idx) => (
                    <div
                      key={ev.id ?? idx}
                      className="flex items-start justify-between gap-4 rounded-lg border border-slate-800/70 bg-[#090b10] px-3 py-2 text-xs"
                    >
                      <div className="space-y-0.5">
                        <span className="font-mono text-[11px] text-indigo-300">
                          {ev.event_type}
                        </span>
                        <p className="text-slate-300">{ev.message}</p>
                      </div>
                      <span className="shrink-0 font-mono text-[10px] text-slate-500">
                        {new Date(ev.created_at).toLocaleTimeString()}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <pre className="overflow-auto rounded-lg border border-slate-800 bg-[#07090e] p-4 font-mono text-[11px] leading-relaxed text-slate-300">
              {JSON.stringify(trace, null, 2)}
            </pre>
          )}
        </div>
      </div>
    </div>
  );
}
