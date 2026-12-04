import { useCallback, useEffect, useState } from 'react';
import { AlertCircle, Bot, Sparkles } from 'lucide-react';
import { api, subscribeToRunStream } from './api/client';
import { ExecutionTimeline } from './components/ExecutionTimeline';
import { ExecutionTraceModal } from './components/ExecutionTraceModal';
import { FinalResultPanel } from './components/FinalResultPanel';
import { PlanApprovalPanel } from './components/PlanApprovalPanel';
import { RunHistoryView } from './components/RunHistoryView';
import { Sidebar, type NavTab } from './components/Sidebar';
import { TaskInputPanel } from './components/TaskInputPanel';
import { ToolsView } from './components/ToolsView';
import type {
  CreatedTaskRecord,
  HealthResponse,
  RunRecord,
  RunSummaryItem,
  ToolStatusInfo,
} from './types/agentops';

const TERMINAL_STATUSES = new Set(['completed', 'failed', 'cancelled']);

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('dashboard');
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [tools, setTools] = useState<ToolStatusInfo[]>([]);
  const [runs, setRuns] = useState<RunSummaryItem[]>([]);
  const [tasks, setTasks] = useState<CreatedTaskRecord[]>([]);
  const [activeRun, setActiveRun] = useState<RunRecord | null>(null);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isActing, setIsActing] = useState(false);
  const [isRefreshingHistory, setIsRefreshingHistory] = useState(false);
  const [errorBanner, setErrorBanner] = useState<string | null>(null);
  const [traceRunId, setTraceRunId] = useState<string | null>(null);

  const refreshMetadata = useCallback(async () => {
    try {
      const [h, t, r, tk] = await Promise.all([
        api.getHealth(),
        api.listTools(),
        api.listRuns(),
        api.listTasks(),
      ]);
      setHealth(h);
      setTools(t);
      setRuns(r);
      setTasks(tk);
    } catch (err) {
      setErrorBanner(
        err instanceof Error
          ? `Backend unreachable: ${err.message}`
          : 'Unable to connect to AgentOps backend.'
      );
    }
  }, []);

  useEffect(() => {
    refreshMetadata();
  }, [refreshMetadata]);

  // Live SSE stream while activeRun is in progress
  useEffect(() => {
    if (!activeRun || TERMINAL_STATUSES.has(activeRun.status)) {
      return;
    }

    const unsubscribe = subscribeToRunStream(
      activeRun.id,
      (updatedRun) => {
        setActiveRun(updatedRun);
        if (
          TERMINAL_STATUSES.has(updatedRun.status) ||
          updatedRun.status === 'awaiting_action_approval'
        ) {
          refreshMetadata();
        }
      },
      () => {
        // Fallback poll once if SSE disconnects
        api
          .getRun(activeRun.id)
          .then((fresh) => setActiveRun(fresh))
          .catch(() => {});
      }
    );

    return unsubscribe;
  }, [activeRun?.id, activeRun?.status, refreshMetadata]);

  const handleSubmitTask = async (task: string, simulateTransientFailure: boolean) => {
    setErrorBanner(null);
    setIsSubmitting(true);
    try {
      const created = await api.createRun(task, simulateTransientFailure);
      setActiveRun(created);
      await refreshMetadata();
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : 'Failed to create workflow run.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleApprovePlan = async () => {
    if (!activeRun) return;
    setErrorBanner(null);
    setIsActing(true);
    try {
      const updated = await api.decidePlan(activeRun.id, true);
      setActiveRun(updated);
      await refreshMetadata();
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : 'Failed to approve plan.');
    } finally {
      setIsActing(false);
    }
  };

  const handleRejectPlan = async () => {
    if (!activeRun) return;
    setErrorBanner(null);
    setIsActing(true);
    try {
      const updated = await api.decidePlan(
        activeRun.id,
        false,
        'Plan rejected by user prior to execution.'
      );
      setActiveRun(updated);
      await refreshMetadata();
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : 'Failed to reject plan.');
    } finally {
      setIsActing(false);
    }
  };

  const handleApproveAction = async (
    stepId: string,
    modifiedArgs?: Record<string, unknown>
  ) => {
    if (!activeRun) return;
    setErrorBanner(null);
    setIsActing(true);
    try {
      const updated = await api.decideAction(activeRun.id, stepId, true, modifiedArgs);
      setActiveRun(updated);
      await refreshMetadata();
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : 'Failed to approve action.');
    } finally {
      setIsActing(false);
    }
  };

  const handleRejectAction = async (stepId: string, reason: string) => {
    if (!activeRun) return;
    setErrorBanner(null);
    setIsActing(true);
    try {
      const updated = await api.decideAction(activeRun.id, stepId, false, undefined, reason);
      setActiveRun(updated);
      await refreshMetadata();
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : 'Failed to reject action.');
    } finally {
      setIsActing(false);
    }
  };

  const handleOpenHistoricalRun = async (runId: string) => {
    setErrorBanner(null);
    try {
      const loaded = await api.getRun(runId);
      setActiveRun(loaded);
      setActiveTab('dashboard');
    } catch (err) {
      setErrorBanner(err instanceof Error ? err.message : 'Failed to load historical run.');
    }
  };

  const handleRefreshHistory = async () => {
    setIsRefreshingHistory(true);
    await refreshMetadata();
    setIsRefreshingHistory(false);
  };

  return (
    <div className="min-h-screen bg-[#090b10] text-slate-100 lg:flex">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        health={health}
        tools={tools}
        runCount={runs.length}
      />

      <main className="flex-1 min-w-0">
        {/* Top bar */}
        <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 bg-[#090b10]/90 px-6 py-3.5 backdrop-blur-md">
          <div>
            <h1 className="text-sm font-semibold text-white">
              {activeTab === 'dashboard'
                ? 'Workflow Execution Console'
                : activeTab === 'history'
                ? 'Execution History'
                : 'Tools & Action Queue'}
            </h1>
            <p className="text-[11px] text-slate-400">
              Structured AI planning, validated tool calls, and human-in-the-loop reliability
            </p>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-800 bg-[#0f131c] px-3 py-1 text-[11px] text-slate-300">
              <span
                className={`h-2 w-2 rounded-full ${
                  health ? 'bg-emerald-400' : 'bg-amber-400 animate-pulse'
                }`}
              />
              {health
                ? `${health.llm_mode === 'openai' ? 'OpenAI' : 'Local Engine'} · ${health.tools_loaded} tools`
                : 'Connecting API...'}
            </span>
          </div>
        </header>

        <div className="mx-auto max-w-6xl space-y-5 p-6">
          {errorBanner && (
            <div className="flex items-center justify-between gap-3 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
              <div className="flex items-center gap-2">
                <AlertCircle className="h-4 w-4 shrink-0 text-rose-400" />
                <span>{errorBanner}</span>
              </div>
              <button
                type="button"
                onClick={() => setErrorBanner(null)}
                className="text-rose-300 hover:text-white"
              >
                Dismiss
              </button>
            </div>
          )}

          {activeTab === 'dashboard' && (
            <>
              <TaskInputPanel
                onSubmitTask={handleSubmitTask}
                onResetRun={() => setActiveRun(null)}
                hasActiveRun={activeRun !== null}
                isSubmitting={isSubmitting}
              />

              {activeRun ? (
                <div className="space-y-5">
                  <PlanApprovalPanel
                    run={activeRun}
                    onApprovePlan={handleApprovePlan}
                    onRejectPlan={handleRejectPlan}
                    isActing={isActing}
                  />

                  <ExecutionTimeline
                    run={activeRun}
                    onApproveAction={handleApproveAction}
                    onRejectAction={handleRejectAction}
                    isActing={isActing}
                  />

                  <FinalResultPanel
                    run={activeRun}
                    onInspectTrace={() => setTraceRunId(activeRun.id)}
                  />
                </div>
              ) : (
                <div className="rounded-xl border border-dashed border-slate-800 bg-[#0d1017] p-10 text-center">
                  <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-xl border border-indigo-500/30 bg-indigo-500/10 text-indigo-400">
                    <Bot className="h-5 w-5" />
                  </div>
                  <h3 className="text-sm font-semibold text-slate-200">
                    Ready to Plan & Execute
                  </h3>
                  <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-slate-400">
                    Enter a business task above or select an example preset. You will inspect and
                    approve the AI&apos;s structured plan before any tool runs, and approve any
                    data-modifying actions along the way.
                  </p>
                  <div className="mt-4 inline-flex items-center gap-1.5 text-[11px] text-slate-500">
                    <Sparkles className="h-3.5 w-3.5 text-indigo-400" />
                    All runs and traces are saved automatically to SQLite.
                  </div>
                </div>
              )}
            </>
          )}

          {activeTab === 'history' && (
            <RunHistoryView
              runs={runs}
              loading={isRefreshingHistory}
              onOpenRun={handleOpenHistoricalRun}
              onRefresh={handleRefreshHistory}
            />
          )}

          {activeTab === 'tools' && <ToolsView tools={tools} tasks={tasks} />}
        </div>
      </main>

      {traceRunId && (
        <ExecutionTraceModal runId={traceRunId} onClose={() => setTraceRunId(null)} />
      )}
    </div>
  );
}

export default App;
