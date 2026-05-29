import React from 'react';
import { Typography, Timeline, Button, Empty } from 'antd';
import { UndoOutlined, RedoOutlined } from '@ant-design/icons';
import { useWorkflowStore } from '../../stores/workflowStore';

const { Text } = Typography;

const History: React.FC = () => {
  const { history, historyIndex, undo, redo } = useWorkflowStore();

  const items = history.map((snap, i) => ({
    color: i === historyIndex ? '#1677ff' : '#d9d9d9',
    children: (
      <div style={{ fontSize: 12 }}>
        <Text
          strong={i === historyIndex}
          style={{ color: i === historyIndex ? '#1677ff' : '#999' }}
        >
          步骤 {i + 1}
        </Text>
        <br />
        <Text type="secondary">
          {snap.nodes.length} 节点 · {snap.edges.length} 连线
        </Text>
      </div>
    ),
  }));

  return (
    <div style={{ padding: 12 }}>
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: 12,
        }}
      >
        <Text strong style={{ fontSize: 13 }}>
          操作历史
        </Text>
        <div style={{ display: 'flex', gap: 4 }}>
          <Button
            size="small"
            icon={<UndoOutlined />}
            disabled={historyIndex <= 0}
            onClick={undo}
          />
          <Button
            size="small"
            icon={<RedoOutlined />}
            disabled={historyIndex >= history.length - 1}
            onClick={redo}
          />
        </div>
      </div>

      {history.length <= 1 ? (
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description="暂无操作记录"
        />
      ) : (
        <div style={{ maxHeight: 300, overflow: 'auto' }}>
          <Timeline items={items} />
        </div>
      )}
    </div>
  );
};

export default History;
