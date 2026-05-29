// ============================================================
// 工作流格式 —— 前后端共享
// 用于序列化/反序列化画布上的完整工作流
// ============================================================

import { IRGraph, IRNode, IREdge } from './nodes';

// --- 工作流元数据 ---

export interface WorkflowMeta {
  id: string;
  name: string;
  description?: string;
  author?: string;
  created_at: string;
  updated_at: string;
  version: string; // 工作流格式版本号
}

// --- 完整工作流 ---

export interface Workflow {
  meta: WorkflowMeta;
  graph: IRGraph;
}

// --- 工作流执行状态 ---

export type ExecutionStatus =
  | 'idle'
  | 'running'
  | 'success'
  | 'error';

export interface NodeExecutionResult {
  node_id: string;
  status: ExecutionStatus;
  row_count?: number;
  elapsed_ms?: number;
  error_message?: string;
  preview_data?: Record<string, unknown>[]; // 前 100 行预览
  columns?: string[]; // 列名列表
}

export interface WorkflowExecutionResult {
  workflow_id: string;
  status: ExecutionStatus;
  node_results: Record<string, NodeExecutionResult>;
  final_row_count?: number;
  total_elapsed_ms?: number;
  error_message?: string;
}

// --- 工作流导出格式（用于保存到文件） ---

export interface WorkflowExport {
  format: 'lixivium/v1';
  workflow: Workflow;
}

// --- 代码生成请求/响应 ---

export type CodeTarget = 'pandas' | 'sql' | 'pyspark';

export interface CodeGenRequest {
  graph: IRGraph;
  target: CodeTarget;
}

export interface CodeGenResponse {
  code: string;
  target: CodeTarget;
  imports?: string[]; // 需要的 import 语句
}
