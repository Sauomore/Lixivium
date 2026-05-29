"""
SQL 代码生成器
将 IR Graph 翻译为 SQL 语句（支持 CTE 链式表达）
"""

from engine.ir.graph import (
    IRGraph, IRNode, NodeCategory,
    FilterConfig, DropNaConfig, FillNaConfig, DropDuplicatesConfig,
    RenameColumnConfig, SelectColumnsConfig, TypeConvertConfig,
    SortConfig, GroupAggConfig, JoinConfig, DeriveColumnConfig,
    InputCsvConfig, InputDbConfig,
)


class SQLCodeGenerator:
    """从 IR Graph 生成 SQL 代码"""

    def __init__(self):
        self._cte_counter = 0
        self._cte_names: dict[str, str] = {}

    def generate(self, graph: IRGraph, dialect: str = "postgresql") -> str:
        try:
            sorted_nodes = graph.topological_sort()
        except ValueError as e:
            return f"-- 错误: {e}"

        lines = [
            "-- ========================================",
            f"-- Auto-generated SQL script by Lixivium",
            f"-- Dialect: {dialect}",
            f"-- Workflow: {graph.name}",
            "-- ========================================",
            "",
        ]

        cte_defs = []
        final_select = ""

        for node in sorted_nodes:
            sql_fragment = self._generate_node(node, graph, dialect)
            if sql_fragment:
                cte_name = self._get_cte_name(node.id)
                if node.category == NodeCategory.SOURCE:
                    cte_defs.append(f"{cte_name} AS (\n{sql_fragment}\n)")
                elif node.category == NodeCategory.TRANSFORM:
                    cte_defs.append(f"{cte_name} AS (\n{sql_fragment}\n)")
                elif node.category == NodeCategory.OUTPUT:
                    final_select = sql_fragment

        if cte_defs:
            lines.append("WITH")
            lines.append(",\n".join(cte_defs))

        if final_select:
            lines.append(final_select)
        else:
            last_cte = self._cte_names.get(sorted_nodes[-1].id, "final")
            lines.append(f"SELECT * FROM {last_cte};")

        lines.append("")
        lines.append("-- === 执行完毕 ===")
        return "\n".join(lines)

    # ---- helpers ----

    def _get_cte_name(self, node_id: str) -> str:
        if node_id not in self._cte_names:
            self._cte_counter += 1
            self._cte_names[node_id] = f"step_{self._cte_counter}"
        return self._cte_names[node_id]

    def _generate_node(self, node: IRNode, graph: IRGraph, dialect: str) -> str:
        method_name = f"_gen_{node.type}"
        if hasattr(self, method_name):
            return getattr(self, method_name)(node, graph, dialect)
        return f"-- 未实现的节点类型: {node.type}"

    def _get_input_cte(self, node: IRNode, graph: IRGraph) -> str:
        preds = graph.get_predecessors(node.id)
        if preds:
            return self._get_cte_name(preds[0].id)
        return "source_table"

    def _quote_ident(self, s: str) -> str:
        return f'"{s}"'

    def _quote_str(self, s: str) -> str:
        return f"'{s.replace("'", "''")}'"

    # ---- SOURCE ----

    def _gen_input_csv(self, node: IRNode, _graph: IRGraph, _dialect: str) -> str:
        cfg: InputCsvConfig = node.config
        safe_path = cfg.file_path.replace('\\', '/')
        return f"  SELECT * FROM read_csv_auto({self._quote_str(safe_path)})"

    def _gen_input_db(self, node: IRNode, _graph: IRGraph, _dialect: str) -> str:
        cfg: InputDbConfig = node.config
        return f"  {cfg.query}"

    # ---- TRANSFORM ----

    def _gen_filter(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: FilterConfig = node.config
        in_cte = self._get_input_cte(node, graph)

        if cfg.operator == "in":
            vals = [self._quote_str(v.strip()) for v in cfg.value.split(",")]
            cond = f"{self._quote_ident(cfg.column)} IN ({', '.join(vals)})"
        elif cfg.operator == "not_in":
            vals = [self._quote_str(v.strip()) for v in cfg.value.split(",")]
            cond = f"{self._quote_ident(cfg.column)} NOT IN ({', '.join(vals)})"
        elif cfg.operator == "contains":
            cond = f"{self._quote_ident(cfg.column)} LIKE '%{cfg.value}%'"
        elif cfg.operator == "matches":
            cond = f"{self._quote_ident(cfg.column)} ~ {self._quote_str(cfg.value)}"
        else:
            cond = f"{self._quote_ident(cfg.column)} {cfg.operator} {self._quote_str(cfg.value)}"
        return f"  SELECT * FROM {in_cte}\n  WHERE {cond}"

    def _gen_drop_na(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: DropNaConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        if cfg.subset:
            conditions = [f"{self._quote_ident(c)} IS NOT NULL" for c in cfg.subset]
            cond = " OR ".join(conditions) if cfg.how == "any" else " AND ".join(conditions)
        else:
            conditions = ["TRUE"]
            cond = "TRUE"
        return f"  SELECT * FROM {in_cte}\n  WHERE {cond}"

    def _gen_fill_na(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: FillNaConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        if cfg.strategy == "value":
            return (
                f"  SELECT *, COALESCE({self._quote_ident(cfg.column)}, {self._quote_str(cfg.value)})"
                f" AS {self._quote_ident(cfg.column)}\n  FROM {in_cte}"
            )
        return f"  -- fill_na strategy '{cfg.strategy}' not fully supported\n  SELECT * FROM {in_cte}"

    def _gen_drop_duplicates(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        in_cte = self._get_input_cte(node, graph)
        return f"  SELECT DISTINCT * FROM {in_cte}"

    def _gen_rename_column(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: RenameColumnConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        aliases = ", ".join(f"{self._quote_ident(old)} AS {self._quote_ident(new)}" for old, new in cfg.columns.items())
        return f"  SELECT *, {aliases} FROM {in_cte}"

    def _gen_select_columns(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: SelectColumnsConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        cols = ", ".join(self._quote_ident(c) for c in cfg.columns)
        return f"  SELECT {cols} FROM {in_cte}"

    def _gen_type_convert(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: TypeConvertConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        type_map = {"int": "INTEGER", "float": "DOUBLE PRECISION", "str": "VARCHAR", "bool": "BOOLEAN", "datetime": "TIMESTAMP"}
        sql_type = type_map.get(cfg.target_type, "VARCHAR")
        return f"  SELECT *, CAST({self._quote_ident(cfg.column)} AS {sql_type}) AS {self._quote_ident(cfg.column)}\n  FROM {in_cte}"

    def _gen_sort(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: SortConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        order_clauses = ", ".join(
            f"{self._quote_ident(c['column'])} {'ASC' if c.get('ascending', True) else 'DESC'}" for c in cfg.columns
        )
        return f"  SELECT * FROM {in_cte}\n  ORDER BY {order_clauses}"

    def _gen_group_agg(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: GroupAggConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        group_cols = ", ".join(self._quote_ident(c) for c in cfg.group_columns)
        agg_cols = ", ".join(
            f"{a['function'].upper()}({self._quote_ident(a['column'])}) AS {self._quote_ident(f'{a['function']}_{a['column']}')}"
            for a in cfg.aggregations
        )
        return f"  SELECT {group_cols}, {agg_cols}\n  FROM {in_cte}\n  GROUP BY {group_cols}"

    def _gen_join(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: JoinConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        right_cte = self._get_cte_name(cfg.right_source) if cfg.right_source in self._cte_names else "right_table"
        join_type = cfg.join_type.upper().replace("OUTER", "FULL OUTER")
        return (
            f"  SELECT *\n  FROM {in_cte}\n  {join_type} JOIN {right_cte}"
            f"\n    ON {in_cte}.{self._quote_ident(cfg.left_on)} = {right_cte}.{self._quote_ident(cfg.right_on)}"
        )

    def _gen_derive_column(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: DeriveColumnConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        return f"  SELECT *, ({cfg.expression}) AS {self._quote_ident(cfg.new_column)}\n  FROM {in_cte}"

    # ---- OUTPUT ----

    def _gen_output_csv(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: OutputCsvConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        return f"-- 导出 CSV: {cfg.file_path}\nCOPY ({in_cte}) TO {self._quote_str(cfg.file_path)} WITH (FORMAT CSV, HEADER);"

    def _gen_output_db(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        cfg: OutputDbConfig = node.config
        in_cte = self._get_input_cte(node, graph)
        return f"-- 输出到表: {cfg.table_name}\nCREATE TABLE {self._quote_ident(cfg.table_name)} AS SELECT * FROM {in_cte};"

    def _gen_output_preview(self, node: IRNode, graph: IRGraph, _dialect: str) -> str:
        in_cte = self._get_input_cte(node, graph)
        return f"SELECT * FROM {in_cte}\nLIMIT 100;"
