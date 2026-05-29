import { create } from 'zustand';
import {
  Node,
  Edge,
  Connection,
  addEdge,
  applyNodeChanges,
  applyEdgeChanges,
  NodeChange,
  EdgeChange,
} from 'reactflow';
import { IRNode, NodeType, NodeConfig, NODE_META_REGISTRY } from '../../../shared/types/nodes';

// ----------------------------------------------------------------
// 辅助
// ----------------------------------------------------------------

let nextId = 0;
const genId = (): string => `node_${++nextId}_${Date.now().toString(36)}`;

function createReactFlowNode(nodeType: NodeType, position: { x: number; y: number }): Node {
  const meta = NODE_META_REGISTRY[nodeType];
  return {
    id: genId(),
    type: 'cleanNode',
    position,
    data: {
      nodeType,
      label: meta.label,
      category: meta.category,
      config: { ...meta.defaultConfig },
    },
  };
}

// ----------------------------------------------------------------
// Store
// ----------------------------------------------------------------

interface WorkflowState {
  nodes: Node[];
  edges: Edge[];
    code: string;           // 当前生成的代码
  codeTarget: 'pandas' | 'sql' | 'pyspark';
  history: { nodes: Node[]; edges: Edge[] }[];
  historyIndex: number;
  historyLength: number;
  drawerNodeId: string | null;

  // Actions
  addNode: (nodeType: NodeType, position: { x: number; y: number }) => void;
  onNodesChange: (changes: NodeChange[]) => void;
  onEdgesChange: (changes: EdgeChange[]) => void;
  onConnect: (connection: Connection) => void;
  updateNodeConfig: (nodeId: string, config: Partial<NodeConfig>) => void;
  setCode: (code: string) => void;
  setCodeTarget: (target: 'pandas' | 'sql' | 'pyspark') => void;
  undo: () => void;
  redo: () => void;
  pushHistory: () => void;
  getIRGraph: () => { nodes: IRNode[]; edges: { id: string; source: string; target: string }[] };
}

export const useWorkflowStore = create<WorkflowState>((set, get) => ({
  nodes: [],
  edges: [],
    code: '',
  codeTarget: 'pandas',
  history: [{ nodes: [], edges: [] }],
  historyIndex: 0,
  historyLength: 1,
  drawerNodeId: null,

  // --- 节点操作 ---

  addNode: (nodeType, position) => {
    const newNode = createReactFlowNode(nodeType, position);
    set((state) => {
      const nodes = [...state.nodes, newNode];
      return { nodes };
    });
    get().pushHistory();
  },

  onNodesChange: (changes) => {
    set((state) => ({
      nodes: applyNodeChanges(changes, state.nodes) as Node[],
    }));
    // 延迟保存历史（在 drag end 时）
  },

  onEdgesChange: (changes) => {
    set((state) => ({
      edges: applyEdgeChanges(changes, state.edges) as Edge[],
    }));
  },

  onConnect: (connection) => {
    set((state) => ({
      edges: addEdge(
        { ...connection, id: `edge_${connection.source}_${connection.target}` },
        state.edges
      ),
    }));
    get().pushHistory();
  },

  updateNodeConfig: (nodeId, config) => {
    set((state) => ({
      nodes: state.nodes.map((n) =>
        n.id === nodeId
          ? { ...n, data: { ...n.data, config: { ...n.data.config, ...config } } }
          : n
      ),
    }));
  },

  setCode: (code) => set({ code }),
  setCodeTarget: (codeTarget) => set({ codeTarget }),

  // --- 历史 ---

  pushHistory: () => {
    set((state) => {
      const snapshot = { nodes: [...state.nodes], edges: [...state.edges] };
      const newHistory = state.history.slice(0, state.historyIndex + 1);
      newHistory.push(snapshot);
      // 限制历史长度
      if (newHistory.length > 50) newHistory.shift();
      return {
        history: newHistory,
        historyIndex: newHistory.length - 1,
        historyLength: newHistory.length,
      };
    });
  },

  undo: () => {
    set((state) => {
      if (state.historyIndex <= 0) return state;
      const idx = state.historyIndex - 1;
      const snap = state.history[idx];
      return {
        nodes: snap.nodes,
        edges: snap.edges,
        historyIndex: idx,
      };
    });
  },

  redo: () => {
    set((state) => {
      if (state.historyIndex >= state.history.length - 1) return state;
      const idx = state.historyIndex + 1;
      const snap = state.history[idx];
      return {
        nodes: snap.nodes,
        edges: snap.edges,
        historyIndex: idx,
      };
    });
  },

  // --- 导出 IR Graph ---

  getIRGraph: () => {
    const { nodes, edges } = get();
    return {
      nodes: nodes.map((n) => ({
        id: n.id,
        type: n.data.nodeType as NodeType,
        label: n.data.label,
        category: n.data.category,
        config: n.data.config,
        position: n.position,
      })),
      edges: edges.map((e) => ({
        id: e.id,
        source: e.source,
        target: e.target,
        sourceHandle: e.sourceHandle || '',
        targetHandle: e.targetHandle || '',
      })),
        };
  },

    openDrawer: (nodeId) => set({ drawerNodeId: nodeId }),
  closeDrawer: () => set({ drawerNodeId: null }),
  removeNode: (nodeId) => set((state) => ({
    nodes: state.nodes.filter((n) => n.id !== nodeId),
    edges: state.edges.filter((e) => e.source !== nodeId && e.target !== nodeId),
  })),
}));
