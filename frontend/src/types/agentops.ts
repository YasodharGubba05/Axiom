export type ToolName = 'crm_lookup' | 'doc_search' | 'task_creator';

export type StepStatus =
  | 'pending'
  | 'running'
  | 'awaiting_approval'
  | 'completed'
  | 'failed'
  | 'skipped';

export type RunStatus =
  | 'planning'
  | 'awaiting_plan_approval'
  | 'running'
  | 'awaiting_action_approval'
  | 'completed'
  | 'failed'
  | 'cancelled';

export type ApprovalStatus = 'not_required' | 'pending' | 'approved' | 'rejected';

export interface AttemptRecord {
  attempt_number: number;
  status: 'success' | 'error';
  error_type: string | null;
  error: string | null;
  input_args: Record<string, unknown>;
  started_at: string;
  finished_at: string;
  duration_ms: number;
}

export interface PlannedStep {
  step_number: number;
  title: string;
  description: string;
  tool_name: ToolName;
  expected_output: string;
  is_critical: boolean;
  requires_approval: boolean;
  planned_args: Record<string, unknown>;
}

export interface ExecutionPlan {
  goal_summary: string;
  reasoning: string;
  steps: PlannedStep[];
}

export interface StepRecord {
  id: string;
  run_id: string;
  step_number: number;
  title: string;
  description: string;
  tool_name: ToolName;
  expected_output: string;
  is_critical: boolean;
  requires_approval: boolean;
  approval_status: ApprovalStatus;
  status: StepStatus;
  input_args: Record<string, unknown>;
  output_data: Record<string, unknown> | null;
  error: string | null;
  retry_count: number;
  attempts: AttemptRecord[];
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
}

export interface FinalResult {
  summary: string;
  completed_actions: string[];
  failed_actions: string[];
  skipped_actions: string[];
  recommendations: string[];
  grounded_in_tools: boolean;
}

export interface RunRecord {
  id: string;
  task: string;
  status: RunStatus;
  llm_mode: 'openai' | 'local';
  llm_model: string;
  simulate_transient_failure: boolean;
  plan: ExecutionPlan | null;
  steps: StepRecord[];
  final_result: FinalResult | null;
  error: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface RunSummaryItem {
  id: string;
  task: string;
  status: RunStatus;
  llm_mode: 'openai' | 'local';
  step_count: number;
  completed_steps: number;
  failed_steps: number;
  created_at: string;
  completed_at: string | null;
}

export interface ToolStatusInfo {
  name: ToolName;
  display_name: string;
  description: string;
  requires_approval: boolean;
  mutates_data: boolean;
  status: 'healthy' | 'degraded';
  total_calls: number;
  failed_calls: number;
  avg_latency_ms: number;
  input_schema: Record<string, unknown>;
}

export interface CreatedTaskRecord {
  task_id: string;
  title: string;
  description: string;
  customer_id: string | null;
  customer_name: string | null;
  priority: string;
  assignee: string;
  due_date: string | null;
  status: string;
  created_at: string;
  run_id: string | null;
}

export interface ExecutionEvent {
  id: number | null;
  run_id: string;
  event_type: string;
  message: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface ExecutionTraceResponse {
  run: RunRecord;
  events: ExecutionEvent[];
  created_tasks: CreatedTaskRecord[];
}

export interface HealthResponse {
  status: 'ok';
  llm_mode: 'openai' | 'local';
  llm_model: string;
  database_connected: boolean;
  tools_loaded: number;
}
