import { create } from 'zustand';

export type ExecutionStatus = 'idle' | 'running' | 'success' | 'error';

interface DataState {
  // 数据预览
  columns: string[];
  rows: Record<string, unknown>[];
  rowCount: number;
  elapsedMs: number | null;
  executionStatus: ExecutionStatus;
  errorMessage: string | null;

  // Actions
  setPreviewData: (data: {
    columns: string[];
    rows: Record<string, unknown>[];
    row_count: number;
    elapsed_ms?: number;
    error?: string;
  }) => void;
  setExecutionStatus: (status: ExecutionStatus) => void;
  clearPreview: () => void;
}

export const useDataStore = create<DataState>((set) => ({
  columns: [],
  rows: [],
  rowCount: 0,
  elapsedMs: null,
  executionStatus: 'idle',
  errorMessage: null,

    setPreviewData: (data) => {
    const isError = data?.error || data?.detail || false;
    if (isError) {
      set({
        executionStatus: 'error',
        errorMessage: data.error || data.detail || '未知错误',
        columns: [],
        rows: [],
        rowCount: 0,
        elapsedMs: null,
      });
    } else {
      set({
        executionStatus: 'success',
        errorMessage: null,
        columns: Array.isArray(data.columns) ? data.columns : [],
        rows: Array.isArray(data.rows) ? data.rows : [],
        rowCount: data.row_count ?? 0,
        elapsedMs: data.elapsed_ms ?? null,
      });
    }
  },

  setExecutionStatus: (status) => set({ executionStatus: status }),
  clearPreview: () =>
    set({
      columns: [],
      rows: [],
      rowCount: 0,
      elapsedMs: null,
      executionStatus: 'idle',
      errorMessage: null,
    }),
}));
