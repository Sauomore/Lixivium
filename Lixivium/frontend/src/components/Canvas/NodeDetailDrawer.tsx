import React, { useState, useEffect, useCallback } from 'react';
import { Drawer, Upload, Button, Input, Select, Space, Table, Tag, message, Typography, Empty, Divider } from 'antd';
import { UploadOutlined, InboxOutlined, DeleteOutlined } from '@ant-design/icons';
import type { UploadProps } from 'antd';
import { NodeType } from '../../../../shared/types/nodes';
import { useWorkflowStore } from '../../stores/workflowStore';

const { Text, Title } = Typography;
const { Dragger } = Upload;

// ---- 列信息展示 ----

interface ColumnInfo {
  name: string;
  dtype: string;
}

const ColumnList: React.FC<{ columns: string[]; onSelect?: (col: string) => void }> = ({ columns, onSelect }) => (
  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
    {columns.map(c => (
      <Tag key={c} style={{ cursor: onSelect ? 'pointer' : 'default', borderRadius: 6 }}
        onClick={() => onSelect?.(c)}>{c}</Tag>
    ))}
  </div>
);

// ---- 主组件 ----

const NodeDetailDrawer: React.FC = () => {
  const { nodes, drawerNodeId, closeDrawer, updateNodeConfig } = useWorkflowStore();
  const node = nodes.find(n => n.id === drawerNodeId);
  const [csvData, setCsvData] = useState<{ columns: string[]; preview: any[]; filePath: string } | null>(null);
  const [uploading, setUploading] = useState(false);

  // 加载已有文件信息
  useEffect(() => {
    if (node && node.data.nodeType === 'input_csv' && node.data.config.file_path) {
      // 可以请求后端重新解析
      setCsvData({ columns: [], preview: [], filePath: node.data.config.file_path });
    } else {
      setCsvData(null);
    }
  }, [drawerNodeId]);

  if (!node) return null;

  const cfg = node.data.config || {};
  const nodeType: NodeType = node.data.nodeType;
  const isOpen = !!drawerNodeId;

  const update = (patch: Record<string, any>) => updateNodeConfig(node.id, patch);

  // ---- CSV 上传 ----
  const uploadProps: UploadProps = {
    name: 'file',
    accept: '.csv',
    showUploadList: false,
    beforeUpload: async (file) => {
      setUploading(true);
      const form = new FormData();
      form.append('file', file);
      try {
        const resp = await fetch('/api/execution/upload-csv', { method: 'POST', body: form });
        if (!resp.ok) { message.error('上传失败'); setUploading(false); return false; }
        const data = await resp.json();
        setCsvData({ columns: data.columns, preview: data.preview_rows, filePath: data.file_path });
        update({ file_path: data.file_path });
        message.success(`解析成功: ${data.columns.length} 列, ${data.row_count} 行`);
      } catch { message.error('网络错误'); }
      setUploading(false);
      return false;
    },
  };

  // ---- 渲染配置表单 ----
  const renderConfig = () => {
    switch (nodeType) {
      // ========== CSV 输入 ==========
      case 'input_csv':
        return (
          <div>
            <Title level={5}>📂 CSV 文件导入</Title>
            <Dragger {...uploadProps} style={{ marginBottom: 16 }}
              disabled={uploading}>
              <p className="ant-upload-drag-icon"><InboxOutlined /></p>
              <p className="ant-upload-text">点击或拖拽 CSV 文件到此处</p>
              <p className="ant-upload-hint">支持 .csv 格式，自动识别分隔符和编码</p>
            </Dragger>
            {csvData?.filePath && (
              <div>
                <Text type="secondary">已加载: </Text>
                <Text code style={{ fontSize: 11 }}>{csvData.filePath.split('/').pop() || csvData.filePath.split('\\').pop()}</Text>
              </div>
            )}
            {csvData?.columns?.length > 0 && (
              <div style={{ marginTop: 12 }}>
                <Text strong>检测到 {csvData.columns.length} 列:</Text>
                <div style={{ marginTop: 4 }}><ColumnList columns={csvData.columns} /></div>
                {csvData.preview.length > 0 && (
                  <Table size="small" style={{ marginTop: 8 }}
                    dataSource={csvData.preview.slice(0, 5)} columns={csvData.columns.map(c => ({ title: c, dataIndex: c, key: c, ellipsis: true }))}
                    pagination={false} scroll={{ x: 'max-content' }} rowKey={(_, i) => String(i)} />
                )}
              </div>
            )}
            <Divider />
            <Space direction="vertical" style={{ width: '100%' }}>
              <Text strong>或手动输入路径:</Text>
              <Input placeholder="/data/input.csv" value={cfg.file_path || ''}
                onChange={e => update({ file_path: e.target.value })} />
            </Space>
          </div>
        );

      // ========== 过滤 ==========
      case 'filter':
        return (
          <Space direction="vertical" style={{ width: '100%' }} size="middle">
            <Title level={5}>🔍 过滤行</Title>
            <div><Text>列名</Text><Input value={cfg.column || ''} onChange={e => update({ column: e.target.value })} placeholder="输入列名" /></div>
            <div><Text>条件</Text>
              <Select style={{ width: '100%' }} value={cfg.operator || '=='} onChange={v => update({ operator: v })}
                options={['==','!=','>','<','>=','<=','in','not_in','contains'].map(o => ({ value: o, label: o }))} />
            </div>
            <div><Text>值</Text><Input value={cfg.value || ''} onChange={e => update({ value: e.target.value })} placeholder="比较值" /></div>
            <Divider />
            <Text type="secondary">预览: {cfg.column ? `${cfg.column} ${cfg.operator || '=='} ${cfg.value || '?'}` : '待配置'}</Text>
          </Space>
        );

      // ========== 删除空值 ==========
      case 'drop_na':
        return (
          <Space direction="vertical" style={{ width: '100%' }} size="middle">
            <Title level={5}>🗑️ 删除空值</Title>
            <div><Text>模式</Text>
              <Select style={{ width: '100%' }} value={cfg.how || 'any'} onChange={v => update({ how: v })}
                options={[{ value: 'any', label: 'any — 任一列为空即删除' }, { value: 'all', label: 'all — 全部为空才删除' }]} />
            </div>
          </Space>
        );

      // ========== 填充空值 ==========
      case 'fill_na':
        return (
          <Space direction="vertical" style={{ width: '100%' }} size="middle">
            <Title level={5}>✏️ 填充空值</Title>
            <div><Text>列名</Text><Input value={cfg.column || ''} onChange={e => update({ column: e.target.value })} placeholder="目标列" /></div>
            <div><Text>策略</Text>
              <Select style={{ width: '100%' }} value={cfg.strategy || 'value'} onChange={v => update({ strategy: v })}
                options={['value','mean','median','mode','ffill','bfill'].map(s => ({ value: s, label: s }))} />
            </div>
            {cfg.strategy === 'value' && <div><Text>填充值</Text><Input value={cfg.value || ''} onChange={e => update({ value: e.target.value })} /></div>}
          </Space>
        );

      // ========== 选择列 ==========
      case 'select_columns':
        return (
          <Space direction="vertical" style={{ width: '100%' }} size="middle">
            <Title level={5}>📋 选择列</Title>
            <div><Text>保留以下列（逗号分隔）</Text>
              <Input.TextArea rows={3} value={Array.isArray(cfg.columns) ? cfg.columns.join(', ') : ''}
                onChange={e => update({ columns: e.target.value.split(',').map((s: string) => s.trim()).filter(Boolean) })}
                placeholder="name, age, email" />
            </div>
          </Space>
        );

      // ========== 类型转换 ==========
      case 'type_convert':
        return (
          <Space direction="vertical" style={{ width: '100%' }} size="middle">
            <Title level={5}>🔄 类型转换</Title>
            <div><Text>列名</Text><Input value={cfg.column || ''} onChange={e => update({ column: e.target.value })} /></div>
            <div><Text>目标类型</Text>
              <Select style={{ width: '100%' }} value={cfg.target_type || 'str'} onChange={v => update({ target_type: v })}
                options={['int','float','str','bool','datetime'].map(t => ({ value: t, label: t }))} />
            </div>
          </Space>
        );

      // ========== 排序 ==========
      case 'sort':
        return (
          <Space direction="vertical" style={{ width: '100%' }} size="middle">
            <Title level={5}>📊 排序</Title>
            <Text type="secondary">格式: {'[{"column":"col","ascending":true}]'}</Text>
            <Input.TextArea rows={4}
              value={Array.isArray(cfg.columns) ? JSON.stringify(cfg.columns, null, 2) : '[{"column":"","ascending":true}]'}
              onChange={e => { try { update({ columns: JSON.parse(e.target.value) }); } catch {} }} />
          </Space>
        );

      // ========== CSV 输出 ==========
      case 'output_csv':
        return (
          <Space direction="vertical" style={{ width: '100%' }} size="middle">
            <Title level={5}>💾 CSV 输出</Title>
            <div><Text>输出路径</Text><Input value={cfg.file_path || ''} onChange={e => update({ file_path: e.target.value })} placeholder="/data/output.csv" /></div>
          </Space>
        );

      default:
        return <Empty description={`"${node.data.label}" 暂无详细配置面板`} />;
    }
  };

  const categoryLabel = { source: '数据源', transform: '清洗变换', output: '输出' }[node.data.category as string] || '';

  return (
    <Drawer
      title={
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <Tag color={node.data.category === 'source' ? 'green' : node.data.category === 'transform' ? 'blue' : 'orange'}>
            {categoryLabel}
          </Tag>
          <span style={{ fontWeight: 700, fontSize: 16 }}>{node.data.label}</span>
        </div>
      }
      placement="right"
      width={420}
      open={isOpen}
      onClose={closeDrawer}
      styles={{ body: { padding: 20 } }}
    >
      {renderConfig()}
    </Drawer>
  );
};

export default NodeDetailDrawer;
