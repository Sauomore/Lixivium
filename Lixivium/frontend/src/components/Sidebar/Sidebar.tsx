import React from 'react';
import { Typography, Tooltip } from 'antd';
import { useReactFlow } from 'reactflow';
import {
  InboxOutlined, FileTextOutlined, FilterOutlined, DeleteOutlined,
  EditOutlined, CopyOutlined, FontSizeOutlined, SwapOutlined,
  SortAscendingOutlined, MergeCellsOutlined, FunctionOutlined,
  TableOutlined, BarChartOutlined, ApiOutlined,
} from '@ant-design/icons';
import { NodeType, NODE_META_REGISTRY, NodeCategory } from '../../../../shared/types/nodes';
import { useWorkflowStore } from '../../stores/workflowStore';

const { Title, Text } = Typography;

const CATEGORY_META: Record<NodeCategory, { label: string; color: string }> = {
  source: { label: '数据源', color: '#10b981' },
  transform: { label: '清洗变换', color: '#6366f1' },
  output: { label: '输出', color: '#f59e0b' },
};

const NODE_ICON: Partial<Record<NodeType, React.ReactNode>> = {
  input_csv: <FileTextOutlined />, input_db: <InboxOutlined />,
  filter: <FilterOutlined />, drop_na: <DeleteOutlined />,
  fill_na: <EditOutlined />, drop_duplicates: <CopyOutlined />,
  rename_column: <FontSizeOutlined />, select_columns: <TableOutlined />,
  type_convert: <SwapOutlined />, sort: <SortAscendingOutlined />,
  group_agg: <BarChartOutlined />, join: <MergeCellsOutlined />,
  derive_column: <FunctionOutlined />, output_csv: <FileTextOutlined />,
  output_db: <InboxOutlined />, output_preview: <ApiOutlined />,
};

function groupByCategory() {
  const groups: Record<NodeCategory, { type: NodeType; label: string; description: string }[]> = {
    source: [], transform: [], output: [],
  };
  for (const [type, meta] of Object.entries(NODE_META_REGISTRY)) {
    groups[meta.category].push({ type: type as NodeType, label: meta.label, description: meta.description });
  }
  return groups;
}

const Sidebar: React.FC = () => {
  const grouped = groupByCategory();
  const addNode = useWorkflowStore(s => s.addNode);
  const reactFlow = useReactFlow();

  const onDragStart = (e: React.DragEvent, nodeType: NodeType) => {
    e.dataTransfer.setData('application/lixivium-node', nodeType);
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleClick = (nodeType: NodeType) => {
    const { x, y, zoom } = reactFlow.getViewport();
    const cx = (window.innerWidth / 2 - x) / zoom - 80;
    const cy = (window.innerHeight / 2 - y) / zoom - 30;
    addNode(nodeType, { x: cx, y: cy });
  };

  return (
    <div style={{ padding: '12px 10px' }}>
      <Title level={5} style={{ marginBottom: 14, paddingLeft: 4, fontSize: 14, color: '#1e293b' }}>
        组件库
      </Title>
      {(['source', 'transform', 'output'] as NodeCategory[]).map(cat => {
        const meta = CATEGORY_META[cat];
        const items = grouped[cat];
        return (
          <div key={cat} style={{ marginBottom: 18 }}>
            <Text type="secondary" style={{ fontSize: 10, fontWeight: 700, textTransform: 'uppercase', paddingLeft: 6, letterSpacing: 1, color: meta.color }}>
              {meta.label}
            </Text>
            <div style={{ marginTop: 6 }}>
              {items.map(item => (
                <Tooltip key={item.type} title={`${item.description}（点击或拖拽添加）`} placement="right">
                  <div
                    draggable
                    onDragStart={e => onDragStart(e, item.type)}
                    onClick={() => handleClick(item.type)}
                    style={{
                      display: 'flex', alignItems: 'center', gap: 10, padding: '10px 12px',
                      marginBottom: 6, borderRadius: 10, cursor: 'pointer', userSelect: 'none',
                      border: '1px solid rgba(255,255,255,0.5)',
                      background: 'rgba(255,255,255,0.4)',
                      backdropFilter: 'blur(6px)',
                      transition: 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)',
                      fontSize: 13, color: '#334155',
                    }}
                    onMouseEnter={e => {
                      e.currentTarget.style.background = 'rgba(255,255,255,0.75)';
                      e.currentTarget.style.transform = 'translateX(4px)';
                      e.currentTarget.style.boxShadow = '0 4px 16px rgba(99,102,241,0.12)';
                    }}
                    onMouseLeave={e => {
                      e.currentTarget.style.background = 'rgba(255,255,255,0.4)';
                      e.currentTarget.style.transform = 'translateX(0)';
                      e.currentTarget.style.boxShadow = 'none';
                    }}
                  >
                    <div style={{
                      width: 30, height: 30, borderRadius: 8,
                      background: `linear-gradient(135deg, ${meta.color}22, ${meta.color}44)`,
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: 13, color: meta.color,
                    }}>
                      {NODE_ICON[item.type] || <ApiOutlined />}
                    </div>
                    <span style={{ fontWeight: 500 }}>{item.label}</span>
                  </div>
                </Tooltip>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default Sidebar;
