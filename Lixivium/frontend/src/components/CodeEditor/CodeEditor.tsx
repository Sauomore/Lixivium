import React, { useCallback, useEffect } from 'react';
import { Button, Space, message, Tooltip, Divider } from 'antd';
import { PlayCircleOutlined, CopyOutlined, DownloadOutlined } from '@ant-design/icons';
import Editor from '@monaco-editor/react';
import { useWorkflowStore } from '../../stores/workflowStore';
import { useDataStore } from '../../stores/dataStore';

type CodeTarget = 'pandas' | 'sql' | 'pyspark';
const LANG: Record<CodeTarget, string> = { pandas: 'python', sql: 'sql', pyspark: 'python' };
const LABEL: Record<CodeTarget, string> = { pandas: '🐼 Pandas', sql: '🗄️ SQL', pyspark: '⚡ PySpark' };

const CodeEditor: React.FC = () => {
  const { code, codeTarget, setCode, setCodeTarget, getIRGraph } = useWorkflowStore();
  const { setPreviewData, setExecutionStatus } = useDataStore();

  const generateCode = useCallback(async (target?: CodeTarget) => {
    const t = target || useWorkflowStore.getState().codeTarget;
    const graph = getIRGraph();
    if (graph.nodes.length === 0) { setCode('# 从左侧拖拽组件到画布开始构建'); return; }
    try {
      const resp = await fetch('/api/codegen/', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ graph, target: t }),
      });
      if (!resp.ok) { const err = await resp.json(); setCode(`# ${err.detail}`); return; }
      setCode((await resp.json()).code);
    } catch (e: any) { setCode(`# 请求失败: ${e.message}`); }
  }, [getIRGraph, setCode]);

  const executePreview = useCallback(async () => {
    const graph = getIRGraph();
    if (graph.nodes.length === 0) return;
    setExecutionStatus('running');
    try {
      const resp = await fetch('/api/execution/preview', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ graph }),
      });
      const text = await resp.text();
      try {
        const data = JSON.parse(text);
        setPreviewData(data);
      } catch {
        setPreviewData({ columns: [], rows: [], row_count: 0, error: text.slice(0, 200) });
      }
    } catch (e: any) {
      setPreviewData({ columns: [], rows: [], row_count: 0, error: e.message });
    }
  }, [getIRGraph, setPreviewData, setExecutionStatus]);

  const copyCode = () => navigator.clipboard.writeText(code).then(
    () => message.success('已复制'), () => message.error('复制失败'));

  const exportCode = () => {
    const ext: Record<CodeTarget, string> = { pandas: 'py', sql: 'sql', pyspark: 'py' };
    const filename = `lixivium_script.${ext[codeTarget]}`;
    const blob = new Blob([code], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
    message.success(`已导出: ${filename}`);
  };

  useEffect(() => { const t = setTimeout(() => generateCode(), 500); return () => clearTimeout(t); }, []);

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* ---- 顶部工具栏 ---- */}
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '6px 10px', gap: 8,
        background: 'rgba(255,255,255,0.4)', backdropFilter: 'blur(8px)',
        borderBottom: '1px solid rgba(0,0,0,0.05)',
        flexWrap: 'nowrap', minHeight: 40,
      }}>
        <div style={{ display: 'flex', gap: 2, background: 'rgba(0,0,0,0.04)', borderRadius: 8, padding: 2, flexShrink: 0 }}>
          {(['pandas', 'sql', 'pyspark'] as CodeTarget[]).map(t => (
            <button key={t} onClick={() => { setCodeTarget(t); generateCode(t); }}
              style={{
                border: 'none', padding: '3px 10px', borderRadius: 6, cursor: 'pointer',
                fontSize: 11, fontWeight: codeTarget === t ? 700 : 400,
                background: codeTarget === t ? 'rgba(255,255,255,0.95)' : 'transparent',
                boxShadow: codeTarget === t ? '0 1px 4px rgba(0,0,0,0.08)' : 'none',
                color: codeTarget === t ? '#6366f1' : '#94a3b8',
                transition: 'all 0.2s', whiteSpace: 'nowrap',
              }}
            >{LABEL[t]}</button>
          ))}
        </div>
        <Space size={4} style={{ flexShrink: 0 }}>
          <Tooltip title="复制代码"><Button size="small" type="text" icon={<CopyOutlined />} onClick={copyCode} /></Tooltip>
          <Tooltip title="导出脚本"><Button size="small" type="text" icon={<DownloadOutlined />} onClick={exportCode} /></Tooltip>
          <Button size="small" type="primary" icon={<PlayCircleOutlined />} onClick={executePreview}
            style={{ background: 'linear-gradient(135deg, #6366f1, #8b5cf6)', border: 'none', borderRadius: 6, fontWeight: 500 }}>
            运行预览</Button>
        </Space>
      </div>
      {/* ---- Monaco ---- */}
      <div style={{ flex: 1, overflow: 'hidden' }}>
        <Editor height="100%" language={LANG[codeTarget]} value={code} theme="vs-light"
          options={{
            readOnly: false, minimap: { enabled: false }, fontSize: 12,
            lineNumbers: 'on', scrollBeyondLastLine: false, wordWrap: 'on',
            automaticLayout: true, tabSize: 2, padding: { top: 8 },
            smoothScrolling: true, cursorBlinking: 'smooth',
          }}
          onChange={val => val !== undefined && setCode(val)}
        />
      </div>
    </div>
  );
};

export default CodeEditor;
