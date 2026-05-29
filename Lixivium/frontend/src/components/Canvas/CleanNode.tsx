import React, { memo, useState } from 'react';
import { Handle, Position, NodeProps } from 'reactflow';
import { Popover, Input, Select, Space } from 'antd';
import {
  SettingOutlined, DeleteOutlined, FileTextOutlined, FilterOutlined,
  EditOutlined, CopyOutlined, FontSizeOutlined, SwapOutlined,
  SortAscendingOutlined, MergeCellsOutlined, FunctionOutlined,
  TableOutlined, BarChartOutlined, ApiOutlined, InboxOutlined,
} from '@ant-design/icons';
import { NodeType } from '../../../../shared/types/nodes';
import { useWorkflowStore } from '../../stores/workflowStore';

const CATEGORY_COLOR: Record<string, string> = {
  source: '#10b981', transform: '#6366f1', output: '#f59e0b',
};

const ICON_MAP: Record<string, React.ReactNode> = {
  input_csv: <FileTextOutlined />, input_db: <InboxOutlined />,
  filter: <FilterOutlined />, drop_na: <DeleteOutlined />,
  fill_na: <EditOutlined />, drop_duplicates: <CopyOutlined />,
  rename_column: <FontSizeOutlined />, select_columns: <TableOutlined />,
  type_convert: <SwapOutlined />, sort: <SortAscendingOutlined />,
  group_agg: <BarChartOutlined />, join: <MergeCellsOutlined />,
  derive_column: <FunctionOutlined />, output_csv: <FileTextOutlined />,
  output_db: <InboxOutlined />, output_preview: <ApiOutlined />,
};

function summary(nodeType: NodeType, cfg: any): string {
  switch (nodeType) {
    case 'input_csv': return cfg.file_path ? `📂 ${cfg.file_path}` : '未指定文件';
    case 'filter': return cfg.column ? `${cfg.column} ${cfg.operator} ${cfg.value}` : '未配置过滤';
    case 'drop_na': return `删除空值 · how=${cfg.how || 'any'}`;
    case 'fill_na': return cfg.column ? `填充 ${cfg.column} ← ${cfg.strategy}` : '未配置填充';
    case 'select_columns': return cfg.columns?.length ? `保留 ${cfg.columns.length} 列` : '未选择列';
    case 'type_convert': return cfg.column ? `${cfg.column} → ${cfg.target_type}` : '未配置';
    case 'sort': return cfg.columns?.length ? `排序: ${cfg.columns.map((c: any) => c.column).join(', ')}` : '未配置';
    case 'rename_column': return cfg.columns ? `重命名 ${Object.keys(cfg.columns).length} 列` : '未配置';
    case 'group_agg': return cfg.group_columns?.length ? `分组: ${cfg.group_columns.join(', ')}` : '未配置';
    case 'derive_column': return cfg.new_column ? `${cfg.new_column} = ${cfg.expression}` : '未配置';
    case 'join': return `${cfg.join_type || 'inner'} join`;
    case 'output_csv': return cfg.file_path ? `📂 ${cfg.file_path}` : '未指定路径';
    case 'output_preview': return '预览前 100 行';
    default: return '';
  }
}

const ConfigPopover: React.FC<{ nodeType: NodeType; config: any; nodeId: string }> = memo(
  ({ nodeType, config, nodeId }) => {
    const update = useWorkflowStore((s) => s.updateNodeConfig);
    const [open, setOpen] = useState(false);

    const fields = () => {
      switch (nodeType) {
        case 'input_csv':
          return <Space direction="vertical" style={{ width: 200 }}>
            <Input size="small" placeholder="文件路径" value={config.file_path || ''}
              onChange={e => update(nodeId, { file_path: e.target.value })} />
          </Space>;
        case 'filter':
          return <Space direction="vertical" style={{ width: 200 }}>
            <Input size="small" placeholder="列名" value={config.column || ''}
              onChange={e => update(nodeId, { column: e.target.value })} />
            <Select size="small" style={{ width: '100%' }} value={config.operator || '=='}
              onChange={v => update(nodeId, { operator: v })}
              options={['==','!=','>','<','>=','<=','in','not_in','contains'].map(o => ({ value: o, label: o }))} />
            <Input size="small" placeholder="值" value={config.value || ''}
              onChange={e => update(nodeId, { value: e.target.value })} />
          </Space>;
        case 'drop_na':
          return <Select size="small" style={{ width: 200 }} value={config.how || 'any'}
            onChange={v => update(nodeId, { how: v })}
            options={[{ value: 'any', label: 'any' }, { value: 'all', label: 'all' }]} />;
        case 'fill_na':
          return <Space direction="vertical" style={{ width: 200 }}>
            <Input size="small" placeholder="列名" value={config.column || ''}
              onChange={e => update(nodeId, { column: e.target.value })} />
            <Select size="small" style={{ width: '100%' }} value={config.strategy || 'value'}
              onChange={v => update(nodeId, { strategy: v })}
              options={['value','mean','median','mode','ffill','bfill'].map(s => ({ value: s, label: s }))} />
            {config.strategy === 'value' && <Input size="small" placeholder="填充值" value={config.value || ''}
              onChange={e => update(nodeId, { value: e.target.value })} />}
          </Space>;
        case 'select_columns':
          return <Input.TextArea size="small" rows={2} placeholder="列名, 逗号分隔"
            value={Array.isArray(config.columns) ? config.columns.join(', ') : ''}
            onChange={e => update(nodeId, { columns: e.target.value.split(',').map((s: string) => s.trim()).filter(Boolean) })} />;
        case 'type_convert':
          return <Space direction="vertical" style={{ width: 200 }}>
            <Input size="small" placeholder="列名" value={config.column || ''}
              onChange={e => update(nodeId, { column: e.target.value })} />
            <Select size="small" style={{ width: '100%' }} value={config.target_type || 'str'}
              onChange={v => update(nodeId, { target_type: v })}
              options={['int','float','str','bool','datetime'].map(t => ({ value: t, label: t }))} />
          </Space>;
        case 'output_csv':
          return <Input size="small" placeholder="输出路径" value={config.file_path || ''}
            onChange={e => update(nodeId, { file_path: e.target.value })} />;
        default:
          return <span style={{ fontSize: 12, color: '#999' }}>无配置项</span>;
      }
    };

    return (
      <Popover content={fields()} title="配置" trigger="click" open={open} onOpenChange={setOpen}>
        <SettingOutlined style={{
          cursor: 'pointer', color: '#6366f1', fontSize: 14,
          transition: 'transform 0.3s', transform: open ? 'rotate(90deg)' : 'rotate(0deg)',
        }} onClick={e => e.stopPropagation()} />
      </Popover>
    );
  }
);
ConfigPopover.displayName = 'ConfigPopover';

const CleanNode: React.FC<NodeProps> = memo(({ data, id, selected }) => {
  const color = CATEGORY_COLOR[data.category as string] || '#999';
  const icon = ICON_MAP[data.nodeType as string] || <ApiOutlined />;
  const openDrawer = useWorkflowStore(s => s.openDrawer);
  const [hover, setHover] = useState(false);

  const handleDelete = (e: React.MouseEvent) => {
    e.stopPropagation();
    useWorkflowStore.setState(s => ({
      nodes: s.nodes.filter(n => n.id !== id),
      edges: s.edges.filter(e => e.source !== id && e.target !== id),
    }));
    useWorkflowStore.getState().pushHistory();
  };

  return (
    <div
      onClick={() => openDrawer(id)}
      onMouseEnter={() => setHover(true)}
      onMouseLeave={() => setHover(false)}
      style={{ position: 'relative',
      background: selected ? 'rgba(255,255,255,0.95)' : 'rgba(255,255,255,0.65)',
      backdropFilter: 'blur(14px)', WebkitBackdropFilter: 'blur(14px)',
      border: selected ? `2px solid ${color}` : '1px solid rgba(255,255,255,0.7)',
      borderRadius: 12, padding: '10px 16px', minWidth: 160,
      boxShadow: selected
        ? `0 8px 32px ${color}33, 0 2px 8px rgba(0,0,0,0.08)`
        : '0 4px 16px rgba(0,0,0,0.04), 0 1px 4px rgba(0,0,0,0.04)',
      transform: selected ? 'scale(1.03)' : 'scale(1)',
      transition: 'all 0.25s cubic-bezier(0.34, 1.56, 0.64, 1)',
      cursor: 'default',
    }}>
      {data.category !== 'source' && (
        <Handle type="target" position={Position.Left} style={{
          background: color, width: 12, height: 12,
          border: '3px solid rgba(255,255,255,0.9)',
          boxShadow: `0 0 8px ${color}66`,
        }} />
      )}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 8 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{
            width: 30, height: 30, borderRadius: 8,
            background: `linear-gradient(135deg, ${color}22, ${color}44)`,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 14, color,
          }}>{icon}</div>
          <span style={{ fontWeight: 600, fontSize: 13, color: '#1e293b' }}>{data.label}</span>
        </div>
        <SettingOutlined style={{
          cursor: 'pointer', color: '#6366f1', fontSize: 14,
          transition: 'transform 0.3s',
        }} onClick={e => { e.stopPropagation(); openDrawer(id); }} />
      </div>
      <div style={{
        marginTop: 8, fontSize: 11, color: '#94a3b8',
        padding: '4px 8px', borderRadius: 6, background: 'rgba(0,0,0,0.02)',
      }}>
        {summary(data.nodeType as NodeType, data.config)}
      </div>
      {data.category !== 'output' && (
        <Handle type="source" position={Position.Right} style={{
          background: color, width: 12, height: 12,
          border: '3px solid rgba(255,255,255,0.9)',
          boxShadow: `0 0 8px ${color}66`,
        }} />
      )}

      {/* 删除按钮 */}
      {hover && (
        <div
          onClick={handleDelete}
          style={{
            position: 'absolute', top: -8, right: -8,
            width: 22, height: 22, borderRadius: '50%',
            background: '#ef4444', color: '#fff',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            cursor: 'pointer', fontSize: 12, fontWeight: 700,
            boxShadow: '0 2px 8px rgba(239,68,68,0.4)',
            transition: 'all 0.2s', lineHeight: 1,
            zIndex: 10,
          }}
          onMouseEnter={e => { e.currentTarget.style.transform = 'scale(1.15)'; }}
          onMouseLeave={e => { e.currentTarget.style.transform = 'scale(1)'; }}
        >✕</div>
      )}
    </div>
  );
});
CleanNode.displayName = 'CleanNode';
export default CleanNode;
