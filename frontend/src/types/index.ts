/** Shared TypeScript types — domain models. */

export type UserRole = "admin" | "supervisor" | "operator";

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  skip: number;
  limit: number;
}

export interface HealthResponse {
  status: string;
  version: string;
}

export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  username: string;
  password: string;
  full_name: string;
}

export type OrderStatus =
  | "draft"
  | "scheduled"
  | "in_progress"
  | "completed"
  | "cancelled"
  | "on_hold";

export type OrderPriority = "low" | "normal" | "high" | "urgent";

export type MachineStatus = "idle" | "running" | "maintenance" | "fault" | "offline";

export type MachineType =
  | "extruder"
  | "strander"
  | "armoring"
  | "jacketing"
  | "capstan"
  | "tester"
  | "spooler";

export type ReportType =
  | "production_summary"
  | "quality"
  | "simulation"
  | "efficiency"
  | "daily";

export type WorkflowStepStatus =
  | "pending"
  | "in_progress"
  | "completed"
  | "skipped"
  | "failed"
  | "rework"
  | "scrapped";

export type WorkflowExecutionStatus =
  | "pending"
  | "running"
  | "completed"
  | "scrapped"
  | "failed"
  | "on_hold";

export interface CableTypeBrief {
  id: string;
  code: string;
  name: string;
}

export interface MachineBrief {
  id: string;
  code: string;
  name: string;
  machine_type: MachineType;
}

export interface ProductionOrder {
  id: string;
  order_number: string;
  cable_type_id: string;
  created_by_user_id: string;
  quantity_m: number;
  status: OrderStatus;
  priority: OrderPriority;
  requested_delivery_date: string | null;
  started_at: string | null;
  completed_at: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
  cable_type?: CableTypeBrief | null;
}

export interface Machine {
  id: string;
  code: string;
  name: string;
  machine_type: MachineType;
  status: MachineStatus;
  location: string;
  capacity_m_per_min: string;
  is_active: boolean;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface Report {
  id: string;
  production_order_id: string;
  generated_by_user_id: string;
  report_type: ReportType;
  title: string;
  summary: string | null;
  content: Record<string, unknown>;
  generated_at: string;
}

export interface WorkflowStep {
  id: string;
  production_order_id: string;
  step_key: string | null;
  step_kind: string | null;
  sequence_order: number;
  step_type: string | null;
  status: WorkflowStepStatus;
  outcome: string | null;
  planned_duration_min: string;
  actual_duration_min: string | null;
  inspection_result: Record<string, unknown> | null;
  rework_attempt: number;
  machine?: MachineBrief | null;
}

export interface WorkflowExecution {
  id: string;
  production_order_id: string;
  template_id: string;
  status: WorkflowExecutionStatus;
  current_step_key: string | null;
  context: Record<string, unknown>;
  started_at: string | null;
  completed_at: string | null;
  steps: WorkflowStep[];
}

export interface SimulationSession {
  session_id: string;
  production_order_id: string;
  order_number: string;
  status: string;
  progress_pct: number;
  sim_time: number;
}

export interface WorkflowNode {
  id: string;
  type: string;
  position: { x: number; y: number };
  data: Record<string, unknown>;
}

export interface WorkflowEdge {
  id: string;
  source: string;
  target: string;
}

export interface Workflow {
  id: string;
  name: string;
  description?: string;
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
}
