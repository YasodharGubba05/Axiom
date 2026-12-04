import type {
  CreatedTaskRecord,
  ExecutionTraceResponse,
  HealthResponse,
  RunRecord,
  RunSummaryItem,
  ToolStatusInfo,
} from '../types/agentops';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(apiUrl(path), {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers || {}),
    },
    ...init,
  });

  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) {
        message = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
      }
    } catch {
      // ignore non-json error body
    }
    throw new Error(message);
  }

  return res.json() as Promise<T>;
}

export const api = {
  getHealth: () => requestJson<HealthResponse>('/api/health'),
  listTools: () => requestJson<ToolStatusInfo[]>('/api/tools'),
  listTasks: () => requestJson<CreatedTaskRecord[]>('/api/tasks'),
  listRuns: () => requestJson<RunSummaryItem[]>('/api/runs'),
  getRun: (runId: string) => requestJson<RunRecord>(`/api/runs/${runId}`),
  getTrace: (runId: string) => requestJson<ExecutionTraceResponse>(`/api/runs/${runId}/trace`),

  createRun: (task: string, simulateTransientFailure: boolean) =>
    requestJson<RunRecord>('/api/runs', {
      method: 'POST',
      body: JSON.stringify({
        task,
        simulate_transient_failure: simulateTransientFailure,
      }),
    }),

  decidePlan: (runId: string, approved: boolean, reason?: string) =>
    requestJson<RunRecord>(`/api/runs/${runId}/plan-decision`, {
      method: 'POST',
      body: JSON.stringify({ approved, reason }),
    }),

  decideAction: (
    runId: string,
    stepId: string,
    approved: boolean,
    modifiedArgs?: Record<string, unknown>,
    reason?: string
  ) =>
    requestJson<RunRecord>(`/api/runs/${runId}/action-decision`, {
      method: 'POST',
      body: JSON.stringify({
        step_id: stepId,
        approved,
        modified_args: modifiedArgs,
        reason,
      }),
    }),
};

export function subscribeToRunStream(
  runId: string,
  onRunUpdate: (run: RunRecord) => void,
  onError?: () => void
): () => void {
  const source = new EventSource(apiUrl(`/api/runs/${runId}/stream`));

  source.onmessage = (event) => {
    try {
      const parsed = JSON.parse(event.data) as { event: string; data: RunRecord };
      if (parsed?.data) {
        onRunUpdate(parsed.data);
      }
    } catch {
      // ignore malformed keepalive
    }
  };

  source.onerror = () => {
    if (onError) onError();
  };

  return () => {
    source.close();
  };
}
