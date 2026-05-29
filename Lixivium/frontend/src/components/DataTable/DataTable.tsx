import React, { useMemo } from 'react';
import { Typography, Tag, Spin, Empty } from 'antd';
import { CheckCircleOutlined, CloseCircleOutlined, LoadingOutlined, TableOutlined } from '@ant-design/icons';
import { AgGridReact } from 'ag-grid-react';
import 'ag-grid-community/styles/ag-grid.css';
import 'ag-grid-community/styles/ag-theme-alpine.css';
import { ColDef } from 'ag-grid-community';
import { useDataStore } from '../../stores/dataStore';

const { Text } = Typography;

const DataTable: React.FC = () => {
  const { columns, rows, rowCount, elapsedMs, executionStatus, errorMessage } = useDataStore();

  const colDefs: ColDef[] = useMemo(() =>
    columns.map(col => ({ field: col, headerName: col, sortable: true, filter: true, resizable: true, flex: 1, minWidth: 100 })),
    [columns]);

  const defaultColDef = useMemo<ColDef>(() => ({ cellStyle: { fontSize: 12 } }), []);

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <div style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '8px 12px',
        background: 'rgba(255,255,255,0.4)',
        backdropFilter: 'blur(8px)',
        borderBottom: '1px solid rgba(0,0,0,0.04)',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{
            width: 28, height: 28, borderRadius: 8,
            background: 'linear-gradient(135deg, #6366f122, #8b5cf644)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            <TableOutlined style={{ color: '#6366f1', fontSize: 14 }} />
          </div>
          <Text strong style={{ fontSize: 13, color: '#1e293b' }}>数据预览</Text>
        </div>
        <div>
          {executionStatus === 'running' && <Tag icon={<LoadingOutlined spin />} color="processing" style={{ borderRadius: 8 }}>执行中</Tag>}
          {executionStatus === 'success' && (
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 11, color: '#94a3b8' }}>
              <Tag icon={<CheckCircleOutlined />} color="success" style={{ borderRadius: 8 }}>{rowCount} 行</Tag>
              {elapsedMs != null && <span>{elapsedMs.toFixed(1)} ms</span>}
            </div>
          )}
          {executionStatus === 'error' && <Tag icon={<CloseCircleOutlined />} color="error" style={{ borderRadius: 8 }}>错误</Tag>}
        </div>
      </div>

      <div style={{ flex: 1, overflow: 'hidden' }}>
        {executionStatus === 'idle' && (
          <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={<span style={{ color: '#94a3b8' }}>点击「运行」预览数据</span>} />
          </div>
        )}
        {executionStatus === 'running' && (
          <div style={{ height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Spin tip="正在执行..." />
          </div>
        )}
        {executionStatus === 'error' && (
          <div style={{ padding: 16 }}><Text type="danger">{errorMessage}</Text></div>
        )}
        {executionStatus === 'success' && columns.length > 0 && rows && rows.length > 0 && (
          <div className="ag-theme-alpine" style={{ height: '100%', width: '100%' }}>
            <AgGridReact rowData={rows} columnDefs={colDefs} defaultColDef={defaultColDef}
              enableCellTextSelection suppressRowClickSelection suppressMovableColumns
              headerHeight={34} rowHeight={30} animateRows={true}
            />
          </div>
        )}
        {executionStatus === 'success' && (!rows || rows.length === 0) && (
          <div style={{ padding: 16, textAlign: 'center', color: '#94a3b8' }}>
            查询结果为空
          </div>
        )}
      </div>
    </div>
  );
};

export default DataTable;
