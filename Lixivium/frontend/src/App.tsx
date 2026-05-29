import React from 'react';
import { Button, Space, Tooltip } from 'antd';
import { SaveOutlined, UndoOutlined, RedoOutlined } from '@ant-design/icons';
import { ReactFlowProvider } from 'reactflow';
import Sidebar from './components/Sidebar/Sidebar';
import Canvas from './components/Canvas/Canvas';
import CodeEditor from './components/CodeEditor/CodeEditor';
import DataTable from './components/DataTable/DataTable';
import NodeDetailDrawer from './components/Canvas/NodeDetailDrawer';
import { useWorkflowStore } from './stores/workflowStore';

const App: React.FC = () => {
  const { undo, redo, historyIndex, historyLength } = useWorkflowStore();

  return (
    <ReactFlowProvider>
      <style>{`
        @keyframes slideInLeft {
          0% { opacity: 0; transform: translateX(-24px); }
          100% { opacity: 1; transform: translateX(0); }
        }
        @keyframes slideInRight {
          0% { opacity: 0; transform: translateX(24px); }
          100% { opacity: 1; transform: translateX(0); }
        }
        @keyframes fadeIn {
          0% { opacity: 0; } 100% { opacity: 1; }
        }
        @keyframes float {
          0%,100% { transform: translateY(0); }
          50% { transform: translateY(-4px); }
        }
      `}</style>

      <div style={{
        height: '100vh', display: 'flex', flexDirection: 'column',
        background: 'linear-gradient(135deg, #e8eaf6 0%, #f5f3ff 30%, #ede9fe 60%, #e0e7ff 100%)',
      }}>

        {/* ====== 顶栏 ====== */}
        <header className="glass" style={{
          height: 52, minHeight: 52, display: 'flex', alignItems: 'center',
          justifyContent: 'space-between', padding: '0 20px',
          margin: '10px 14px 0 14px', borderRadius: 14, zIndex: 100,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <span style={{ fontWeight: 800, fontSize: 18, letterSpacing: -0.5 }}>
              Lixivium
            </span>
          </div>
          <Space size="small">
            <Tooltip title="撤销"><Button icon={<UndoOutlined />} size="small" shape="circle"
              disabled={historyIndex <= 0} onClick={undo}
              className="glass" style={{ border: 'none' }} /></Tooltip>
            <Tooltip title="重做"><Button icon={<RedoOutlined />} size="small" shape="circle"
              disabled={historyIndex >= historyLength - 1} onClick={redo}
              className="glass" style={{ border: 'none' }} /></Tooltip>
            <div style={{ width: 1, height: 20, background: 'rgba(0,0,0,0.1)', margin: '0 4px' }} />
            <Button icon={<SaveOutlined />} size="small" type="primary"
              style={{ background: 'linear-gradient(135deg, #6366f1, #8b5cf6)', border: 'none', borderRadius: 8, fontWeight: 600 }}>
              保存</Button>
          </Space>
        </header>

        {/* ====== 三栏主体 ====== */}
        <div style={{ flex: 1, display: 'flex', overflow: 'hidden', padding: '10px 14px 14px 14px', gap: 10 }}>

          {/* 左：组件库 200px */}
          <aside className="glass" style={{
            width: 200, minWidth: 200, overflowY: 'auto', borderRadius: 14,
            animation: 'slideInLeft 0.5s cubic-bezier(0.34, 1.56, 0.64, 1)',
          }}><Sidebar /></aside>

          {/* 中：画布 */}
          <main className="glass" style={{
            flex: 1, overflow: 'hidden', borderRadius: 14,
            animation: 'fadeIn 0.6s ease-out',
          }}><Canvas /></main>

          {/* 右：代码 + 数据 480px */}
          <aside className="glass" style={{
            width: 480, minWidth: 480, display: 'flex', flexDirection: 'column',
            overflow: 'hidden', borderRadius: 14,
            animation: 'slideInRight 0.5s cubic-bezier(0.34, 1.56, 0.64, 1)',
          }}>
            <div style={{ flex: '0 0 48%', overflow: 'hidden' }}>
              <CodeEditor />
            </div>
            <div style={{ flex: '1 1 auto', overflow: 'hidden', borderTop: '1px solid rgba(0,0,0,0.05)' }}>
              <DataTable />
            </div>
          </aside>

        </div>
        <NodeDetailDrawer />
      </div>
    </ReactFlowProvider>
  );
};

export default App;
