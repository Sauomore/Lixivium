// ============================================================
// 清洗节点类型定义 —— 前后端共享
// ============================================================

// --- 节点基础类型 ---

export type NodeCategory =
  | 'source'      // 数据源
  | 'transform'   // 数据清洗/转换
  | 'output';     // 输出

export type NodeType =
  // 数据源
  | 'input_csv'
  | 'input_db'
  // 清洗/转换
  | 'filter'
  | 'drop_na'
  | 'fill_na'
  | 'drop_duplicates'
  | 'rename_column'
  | 'select_columns'
  | 'type_convert'
  | 'sort'
  | 'group_agg'
  | 'join'
  | 'derive_column'
  // 输出
  | 'output_csv'
  | 'output_db'
  | 'output_preview';

// --- 节点配置 ---

export interface BaseNodeConfig {
  comment?: string;
}

export interface InputCsvConfig extends BaseNodeConfig {
  file_path: string;
  delimiter?: string;
  has_header?: boolean;
  encoding?: string;
}

export interface InputDbConfig extends BaseNodeConfig {
  connection_string: string;
  query: string;
}

export interface FilterConfig extends BaseNodeConfig {
  column: string;
  operator: '==' | '!=' | '>' | '<' | '>=' | '<=' | 'in' | 'not_in' | 'contains' | 'matches';
  value: string;
}

export interface DropNaConfig extends BaseNodeConfig {
  how?: 'any' | 'all';
  subset?: string[];
}

export interface FillNaConfig extends BaseNodeConfig {
  column: string;
  value: string;
  strategy?: 'value' | 'mean' | 'median' | 'mode' | 'ffill' | 'bfill';
}

export interface DropDuplicatesConfig extends BaseNodeConfig {
  subset?: string[];
  keep?: 'first' | 'last' | false;
}

export interface RenameColumnConfig extends BaseNodeConfig {
  columns: Record<string, string>; // old_name → new_name
}

export interface SelectColumnsConfig extends BaseNodeConfig {
  columns: string[];
}

export interface TypeConvertConfig extends BaseNodeConfig {
  column: string;
  target_type: 'int' | 'float' | 'str' | 'bool' | 'datetime';
}

export interface SortConfig extends BaseNodeConfig {
  columns: { column: string; ascending: boolean }[];
}

export interface GroupAggConfig extends BaseNodeConfig {
  group_columns: string[];
  aggregations: { column: string; function: 'sum' | 'mean' | 'count' | 'min' | 'max' }[];
}

export interface JoinConfig extends BaseNodeConfig {
  join_type: 'left' | 'right' | 'inner' | 'outer';
  left_on: string;
  right_on: string;
  right_source: string; // reference to another input node
}

export interface DeriveColumnConfig extends BaseNodeConfig {
  new_column: string;
  expression: string; // e.g. "col_a + col_b" or "col_a * 100"
}

export interface OutputCsvConfig extends BaseNodeConfig {
  file_path: string;
  delimiter?: string;
}

export interface OutputDbConfig extends BaseNodeConfig {
  connection_string: string;
  table_name: string;
  if_exists?: 'replace' | 'append' | 'fail';
}

export type NodeConfig =
  | InputCsvConfig
  | InputDbConfig
  | FilterConfig
  | DropNaConfig
  | FillNaConfig
  | DropDuplicatesConfig
  | RenameColumnConfig
  | SelectColumnsConfig
  | TypeConvertConfig
  | SortConfig
  | GroupAggConfig
  | JoinConfig
  | DeriveColumnConfig
  | OutputCsvConfig
  | OutputDbConfig;

// --- IR 节点 ---

export interface IRNode {
  id: string;
  type: NodeType;
  label: string;
  category: NodeCategory;
  config: NodeConfig;
  position: { x: number; y: number };
}

// --- 边 ---

export interface IREdge {
  id: string;
  source: string;   // source node id
  target: string;   // target node id
  sourceHandle?: string;
  targetHandle?: string;
}

// --- 操作图 ---

export interface IRGraph {
  id: string;
  name: string;
  nodes: IRNode[];
  edges: IREdge[];
  created_at: string;
  updated_at: string;
}

// --- 节点元信息（用于侧边栏展示） ---

export interface NodeMeta {
  type: NodeType;
  label: string;
  category: NodeCategory;
  description: string;
  defaultConfig: Partial<NodeConfig>;
}

export const NODE_META_REGISTRY: Record<NodeType, NodeMeta> = {
  input_csv: {
    type: 'input_csv',
    label: 'CSV 输入',
    category: 'source',
    description: '从 CSV 文件读取数据',
    defaultConfig: { file_path: '', delimiter: ',' },
  },
  input_db: {
    type: 'input_db',
    label: '数据库输入',
    category: 'source',
    description: '从数据库表读取数据',
    defaultConfig: { connection_string: '', query: 'SELECT * FROM table' },
  },
  filter: {
    type: 'filter',
    label: '过滤行',
    category: 'transform',
    description: '按条件筛选行',
    defaultConfig: { column: '', operator: '==', value: '' },
  },
  drop_na: {
    type: 'drop_na',
    label: '删除空值',
    category: 'transform',
    description: '删除含空值的行',
    defaultConfig: { how: 'any' },
  },
  fill_na: {
    type: 'fill_na',
    label: '填充空值',
    category: 'transform',
    description: '用指定值填充空值',
    defaultConfig: { column: '', value: '', strategy: 'value' },
  },
  drop_duplicates: {
    type: 'drop_duplicates',
    label: '去重',
    category: 'transform',
    description: '删除重复行',
    defaultConfig: { keep: 'first' },
  },
  rename_column: {
    type: 'rename_column',
    label: '列重命名',
    category: 'transform',
    description: '重命名指定列',
    defaultConfig: { columns: {} },
  },
  select_columns: {
    type: 'select_columns',
    label: '选择列',
    category: 'transform',
    description: '保留指定列，丢弃其余',
    defaultConfig: { columns: [] },
  },
  type_convert: {
    type: 'type_convert',
    label: '类型转换',
    category: 'transform',
    description: '转换列的数据类型',
    defaultConfig: { column: '', target_type: 'str' },
  },
  sort: {
    type: 'sort',
    label: '排序',
    category: 'transform',
    description: '按列排序',
    defaultConfig: { columns: [] },
  },
  group_agg: {
    type: 'group_agg',
    label: '分组聚合',
    category: 'transform',
    description: '按列分组并聚合',
    defaultConfig: { group_columns: [], aggregations: [] },
  },
  join: {
    type: 'join',
    label: '连接',
    category: 'transform',
    description: '连接两个数据源',
    defaultConfig: { join_type: 'inner', left_on: '', right_on: '', right_source: '' },
  },
  derive_column: {
    type: 'derive_column',
    label: '派生列',
    category: 'transform',
    description: '基于表达式创建新列',
    defaultConfig: { new_column: '', expression: '' },
  },
  output_csv: {
    type: 'output_csv',
    label: 'CSV 输出',
    category: 'output',
    description: '输出为 CSV 文件',
    defaultConfig: { file_path: '' },
  },
  output_db: {
    type: 'output_db',
    label: '数据库输出',
    category: 'output',
    description: '输出到数据库表',
    defaultConfig: { connection_string: '', table_name: '', if_exists: 'replace' },
  },
  output_preview: {
    type: 'output_preview',
    label: '数据预览',
    category: 'output',
    description: '在表格中预览数据',
    defaultConfig: {},
  },
};
