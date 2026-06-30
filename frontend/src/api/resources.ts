import type {
  Machine,
  MachineStatus,
  MachineType,
  PaginatedResponse,
  ProductionOrder,
  Report,
  ReportType,
  OrderStatus,
  WorkflowExecution,
  WorkflowStep,
  SimulationSession,
} from "../types";
import { apiClient } from "./client";

export interface ListParams {
  skip?: number;
  limit?: number;
  search?: string;
}

export async function fetchProductionOrders(
  params: ListParams & { status?: OrderStatus; priority?: string } = {},
): Promise<PaginatedResponse<ProductionOrder>> {
  const { data } = await apiClient.get<PaginatedResponse<ProductionOrder>>("/production-orders", {
    params,
  });
  return data;
}

export async function fetchMachines(
  params: ListParams & {
    machine_type?: MachineType;
    status?: MachineStatus;
    is_active?: boolean;
  } = {},
): Promise<PaginatedResponse<Machine>> {
  const { data } = await apiClient.get<PaginatedResponse<Machine>>("/machines", { params });
  return data;
}

export async function fetchReports(
  params: ListParams & { report_type?: ReportType; production_order_id?: string } = {},
): Promise<PaginatedResponse<Report>> {
  const { data } = await apiClient.get<PaginatedResponse<Report>>("/reports", { params });
  return data;
}

export async function fetchWorkflowSteps(
  params: ListParams & { production_order_id?: string; status?: string } = {},
): Promise<PaginatedResponse<WorkflowStep>> {
  const { data } = await apiClient.get<PaginatedResponse<WorkflowStep>>("/workflows", { params });
  return data;
}

export async function fetchWorkflowExecution(
  orderId: string,
): Promise<WorkflowExecution> {
  const { data } = await apiClient.get<WorkflowExecution>(`/workflows/executions/${orderId}`);
  return data;
}

export async function fetchSimulations(): Promise<SimulationSession[]> {
  const { data } = await apiClient.get<SimulationSession[]>("/simulations");
  return data;
}
