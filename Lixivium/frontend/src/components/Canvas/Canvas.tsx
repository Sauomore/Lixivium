import React, { useCallback, useRef, useState } from 'react';
import ReactFlow, { Background, Controls, MiniMap, Panel, useReactFlow } from 'reactflow';
import 'reactflow/dist/style.css';
import { message, Spin } from 'antd';
import { NodeType, NODE_META_REGISTRY } from '../../../../shared/types/nodes';
import { useWorkflowStore } from '../../stores/workflowStore';
import CleanNode from './CleanNode';
import { BulbOutlined, CloudUploadOutlined } from '@ant-design/icons';

const nodeTypes = { cleanNode: CleanNode };

const Canvas: React.FC = () => {
  const wrapperRef = useRef<HTMLDivElement>(null);
  const { screenToFlowPosition } = useReactFlow();
  const { nodes, edges, onNodesChange, onEdgesChange, onConnect, addNode } = useWorkflowStore();
  const [fileDragging, setFileDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const dragCounter = useRef(0);

  // ---- 拖拽悬停检测 ----
  const onDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    // 检查是否拖的是文件（非侧边栏节点）
    if (e.dataTransfer.types.includes('Files')) {
      e.dataTransfer.dropEffect = 'copy';
    } else {
      e.dataTransfer.dropEffect = 'move';
    }
  }, []);

  const onDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    dragCounter.current++;
    if (e.dataTransfer.types.includes('Files')) {
      setFileDragging(true);
    }
  }, []);

  const onDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    dragCounter.current--;
    if (dragCounter.current <= 0) {
      dragCounter.current = 0;
      setFileDragging(false);
    }
  }, []);

  // ---- 放置处理 ----
  const onDrop = useCallback(async (e: React.DragEvent) => {
    e.preventDefault();
    setFileDragging(false);
    dragCounter.current = 0;

    // 先检查是否是侧边栏节点拖拽
    const nodeType = e.dataTransfer.getData('application/lixivium-node') as NodeType;
    if (nodeType && NODE_META_REGISTRY[nodeType]) {
      const pos = screenToFlowPosition({ x: e.clientX, y: e.clientY });
      addNode(nodeType, pos);
      return;
    }

    // 检查是否是文件拖拽（CSV 等）
    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      for (let i = 0; i < files.length; i++) {
        const file = files[i];
        if (!file.name.toLowerCase().endsWith('.csv')) {
          message.warning(`跳过非 CSV 文件: ${file.name}`);
          continue;
        }

        setUploading(true);
        const form = new FormData();
        form.append('file', file);

        try {
          const resp = await fetch('/api/execution/upload-csv', {
            method: 'POST',
            body: form,
          });
          if (!resp.ok) {
            let errMsg = `HTTP ${resp.status}`;
            try { const err = await resp.json(); errMsg = err.detail || errMsg; } catch { errMsg = `${resp.status} ${resp.statusText}`; }
            message.error(`上传失败: ${errMsg}`);
            continue;
          }
          const data = await resp.json();

          // 在放置位置创建 input_csv 节点
          const pos = screenToFlowPosition({ x: e.clientX, y: e.clientY + i * 40 });
          const state = useWorkflowStore.getState();
          const meta = NODE_META_REGISTRY['input_csv'];

          // 直接操作 store 来创建带文件路径的节点
          const genId = () => `node_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 6)}`;
          const newNode = {
            id: genId(),
            type: 'cleanNode',
            position: pos,
            data: {
              nodeType: 'input_csv' as NodeType,
              label: meta.label,
              category: meta.category,
              config: { ...meta.defaultConfig, file_path: data.file_path },
            },
          };
          useWorkflowStore.setState(s => ({
            nodes: [...s.nodes, newNode],
          }));
          useWorkflowStore.getState().pushHistory();

          message.success(`${file.name} → ${data.columns.length} 列, ${data.row_count} 行`);
                } catch (err: any) {
            message.error(`网络错误: ${file.name} — ${err?.message || '后端未启动或连接被拒'}`);
        }
      }
      setUploading(false);
    }
  }, [screenToFlowPosition, addNode]);

  const handleNodesChange = useCallback((changes: any[]) => {
    onNodesChange(changes);
    const hasDragEnd = changes.some(c => c.type === 'position' && c.dragging === false);
    if (hasDragEnd) setTimeout(() => useWorkflowStore.getState().pushHistory(), 0);
  }, [onNodesChange]);

  return (
    <div ref={wrapperRef}
      style={{ flex: 1, width: '100%', height: '100%', position: 'relative' }}
      onDragOver={onDragOver}
      onDragEnter={onDragEnter}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
    >
      <ReactFlow
        nodes={nodes} edges={edges}
        onNodesChange={handleNodesChange} onEdgesChange={onEdgesChange}
        onConnect={onConnect} nodeTypes={nodeTypes}
        fitView deleteKeyCode={['Backspace', 'Delete']}
        multiSelectionKeyCode="Shift" snapToGrid snapGrid={[15, 15]}
        defaultEdgeOptions={{
          animated: true,
          style: { stroke: '#818cf8', strokeWidth: 2.5 },
        }}
      >
        <Background gap={24} color="rgba(99,102,241,0.06)" />
        <Controls style={{ borderRadius: 10 }} />
        <MiniMap
          nodeStrokeColor="#6366f1" nodeColor="rgba(255,255,255,0.7)"
          maskColor="rgba(0,0,0,0.04)" style={{ borderRadius: 10, border: '1px solid rgba(255,255,255,0.5)' }}
        />
        <Panel position="bottom-center">
          <div style={{
            padding: '8px 20px', borderRadius: 20, fontSize: 12,
            background: 'rgba(255,255,255,0.5)', backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255,255,255,0.6)',
            color: '#94a3b8', display: 'flex', alignItems: 'center', gap: 6,
            boxShadow: '0 2px 12px rgba(0,0,0,0.04)',
          }}>
            <BulbOutlined style={{ color: '#6366f1' }} />
            拖拽组件或 CSV 文件到画布 · 连接节点构建清洗流程
          </div>
        </Panel>
      </ReactFlow>

      {/* ---- 文件拖入覆盖层 ---- */}
      {fileDragging && (
        <div style={{
          position: 'absolute', inset: 0, zIndex: 200,
          background: 'rgba(99,102,241,0.08)',
          backdropFilter: 'blur(4px)',
          border: '3px dashed #6366f1', borderRadius: 12,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          flexDirection: 'column', gap: 12,
          transition: 'all 0.2s',
        }}>
          <CloudUploadOutlined style={{ fontSize: 48, color: '#6366f1' }} />
          <span style={{ fontSize: 16, fontWeight: 600, color: '#6366f1' }}>
            释放以导入 CSV 文件
          </span>
          <span style={{ fontSize: 12, color: '#94a3b8' }}>
            自动识别列结构并创建数据源节点
          </span>
        </div>
      )}

      {/* ---- 上传中遮罩 ---- */}
      {uploading && (
        <div style={{
          position: 'absolute', inset: 0, zIndex: 200,
          background: 'rgba(255,255,255,0.4)',
          backdropFilter: 'blur(2px)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
        }}>
          <Spin tip="正在解析 CSV 文件..." size="large" />
        </div>
      )}
    </div>
  );
};

export default Canvas;
