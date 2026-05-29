"""
DuckDB 执行引擎
用于实时数据预览 —— 将 IR Graph 编译为 SQL 在 DuckDB 中执行
"""

import duckdb
from typing import Optional

from engine.ir.graph import IRGraph, IRNode, NodeCategory
from engine.codegen.sql_gen import SQLCodeGenerator


class DuckDBExecutor:
    """使用 DuckDB 执行 IR Graph 进行实时预览"""

    def __init__(self, db_path: str = ":memory:"):
        self._conn = duckdb.connect(db_path)
        self._sql_gen = SQLCodeGenerator()

    def execute(self, graph: IRGraph, csv_file_map: dict[str, str] | None = None) -> dict:
        """
        执行 IR Graph

        Args:
            graph: IR 操作图
            csv_file_map: 将 input_csv 节点的 id 映射到实际文件路径

        Returns:
            {
                "columns": [...],
                "rows": [{...}, ...],
                "row_count": int,
                "elapsed_ms": float,
            }
        """
        import time
        start = time.time()

        # 如果有 CSV 映射，先注册为 DuckDB 表
        if csv_file_map:
            for node_id, file_path in csv_file_map.items():
                try:
                    safe_path = file_path.replace('\\', '/')
                    self._conn.execute(
                        f"CREATE OR REPLACE VIEW {node_id} AS "
                        f"SELECT * FROM read_csv_auto('{safe_path}')"
                    )
                except Exception as e:
                    return {"error": f"读取 CSV 失败: {e}", "columns": [], "rows": [], "row_count": 0}

        # Generate and fix SQL (normalize Windows paths for DuckDB)
        sql = self._sql_gen.generate(graph)
        sql = sql.replace('\\', '/')

        try:
            result = self._conn.execute(sql)
            columns = [desc[0] for desc in result.description]
            rows = result.fetchall()
            rows_as_dicts = [
                {columns[i]: self._safe_convert(v) for i, v in enumerate(row)}
                for row in rows
            ]

            elapsed_ms = (time.time() - start) * 1000

            return {
                "columns": columns,
                "rows": rows_as_dicts,
                "row_count": len(rows),
                "elapsed_ms": round(elapsed_ms, 2),
            }
        except Exception as e:
            return {
                "error": str(e),
                "columns": [],
                "rows": [],
                "row_count": 0,
            }

    @staticmethod
    def _safe_convert(value):
        """将 DuckDB 返回的值转为 JSON 可序列化的类型"""
        import datetime
        import decimal

        if value is None:
            return None
        if isinstance(value, (datetime.date, datetime.datetime)):
            return value.isoformat()
        if isinstance(value, decimal.Decimal):
            return float(value)
        if isinstance(value, bytes):
            return value.decode("utf-8", errors="replace")
        return value

    def close(self):
        self._conn.close()
