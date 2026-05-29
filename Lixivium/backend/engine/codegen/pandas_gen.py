"""
Pandas 代码生成器
将 IR Graph 翻译为可执行的 Pandas Python 代码
"""

from engine.ir.graph import (
    IRGraph, IRNode, NodeCategory,
    FilterConfig, DropNaConfig, FillNaConfig, DropDuplicatesConfig,
    RenameColumnConfig, SelectColumnsConfig, TypeConvertConfig,
    SortConfig, GroupAggConfig, JoinConfig, DeriveColumnConfig,
    InputCsvConfig, InputDbConfig, OutputCsvConfig, OutputDbConfig,
)

# 操作符映射：IR → Pandas
_OP_MAP = {
    "==": "==",
    "!=": "!=",
    ">": ">",
    "<": "<",
    ">=": ">=",
    "<=": "<=",
    "in": ".isin({val_list})",
    "not_in": ".isin({val_list}) == False",
    "contains": ".str.contains({val})",
    "matches": ".str.match({val})",
}


class PandasCodeGenerator:
    """从 IR Graph 生成 Pandas 代码"""

    def __init__(self):
        self._var_counter = 0
        self._var_names: dict[str, str] = {}  # node_id → variable name

    def generate(self, graph: IRGraph) -> str:
        """主入口：生成完整的 Pandas 脚本"""
        try:
            sorted_nodes = graph.topological_sort()
        except ValueError as e:
            return f"# 错误: {e}"

        lines: list[str] = []
        lines.append("# ========================================")
        lines.append("# Auto-generated Pandas script by Lixivium")
        lines.append(f"# Workflow: {graph.name}")
        lines.append("# ========================================")
        lines.append("")
        lines.append("import pandas as pd")
        lines.append("")
        lines.append("")

        for node in sorted_nodes:
            code = self._generate_node(node, graph)
            if code:
                lines.append(code)
                lines.append("")

        lines.append("# === 执行完毕 ===")
        return "\n".join(lines)

    # ----------------------------------------------------------------
    # 节点级代码生成
    # ----------------------------------------------------------------

    def _generate_node(self, node: IRNode, graph: IRGraph) -> str:
        method_name = f"_gen_{node.type}"
        if hasattr(self, method_name):
            return getattr(self, method_name)(node, graph)
        return f"# 未实现的节点类型: {node.type}"

    def _assign_var(self, node_id: str) -> str:
        """自动分配变量名"""
        if node_id not in self._var_names:
            self._var_counter += 1
            self._var_names[node_id] = f"df_{self._var_counter}"
        return self._var_names[node_id]

    def _get_input_var(self, node: IRNode, graph: IRGraph) -> str:
        """获取当前节点的输入变量名（来自前驱节点）"""
        preds = graph.get_predecessors(node.id)
        if preds and preds[0].id in self._var_names:
            return self._var_names[preds[0].id]
        return "df_0"  # fallback

    def _quote(self, s: str) -> str:
        """安全引号包裹字符串值"""
        return repr(s)

    # --- SOURCE ---

    def _gen_input_csv(self, node: IRNode, _graph: IRGraph) -> str:
        cfg: InputCsvConfig = node.config
        var = self._assign_var(node.id)
        kwargs = [f"filepath_or_buffer={self._quote(cfg.file_path)}"]
        if cfg.delimiter and cfg.delimiter != ",":
            kwargs.append(f"sep={self._quote(cfg.delimiter)}")
        if cfg.encoding != "utf-8":
            kwargs.append(f"encoding={self._quote(cfg.encoding)}")
        return f"# 读取 CSV: {cfg.file_path}\n{var} = pd.read_csv({', '.join(kwargs)})"

    def _gen_input_db(self, node: IRNode, _graph: IRGraph) -> str:
        cfg: InputDbConfig = node.config
        var = self._assign_var(node.id)
        lines = [
            f"# 从数据库读取: {cfg.connection_string}",
            f"import sqlalchemy",
            f"engine = sqlalchemy.create_engine({self._quote(cfg.connection_string)})",
            f"{var} = pd.read_sql({self._quote(cfg.query)}, engine)",
        ]
        return "\n".join(lines)

    # --- TRANSFORM ---

    def _gen_filter(self, node: IRNode, graph: IRGraph) -> str:
        cfg: FilterConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        op_template = _OP_MAP.get(cfg.operator, "== {val}")
        if cfg.operator == "in":
            vals = [v.strip() for v in cfg.value.split(",")]
            op_expr = f".isin({vals})"
        elif cfg.operator == "not_in":
            vals = [v.strip() for v in cfg.value.split(",")]
            op_expr = f".isin({vals}) == False"
        elif cfg.operator in ("contains", "matches"):
            method = "contains" if cfg.operator == "contains" else "match"
            op_expr = f".str.{method}({self._quote(cfg.value)})"
        else:
            op_expr = f" {cfg.operator} {self._quote(cfg.value)}"

        return (
            f"# 过滤: {cfg.column} {cfg.operator} {cfg.value}\n"
            f"{out_var} = {in_var}[{in_var}[{self._quote(cfg.column)}]{op_expr}]"
        )

    def _gen_drop_na(self, node: IRNode, graph: IRGraph) -> str:
        cfg: DropNaConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        kwargs = [f"how={self._quote(cfg.how)}"]
        if cfg.subset:
            kwargs.append(f"subset={cfg.subset}")

        return (
            f"# 删除空值: how={cfg.how}\n"
            f"{out_var} = {in_var}.dropna({', '.join(kwargs)})"
        )

    def _gen_fill_na(self, node: IRNode, graph: IRGraph) -> str:
        cfg: FillNaConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        if cfg.strategy == "value":
            return (
                f"# 填充空值: {cfg.column} ← {cfg.value}\n"
                f"{out_var} = {in_var}.copy()\n"
                f"{out_var}[{self._quote(cfg.column)}] = {out_var}[{self._quote(cfg.column)}].fillna({self._quote(cfg.value)})"
            )
        elif cfg.strategy in ("ffill", "bfill"):
            method = "ffill" if cfg.strategy == "ffill" else "bfill"
            return (
                f"# 填充空值: {cfg.column} ← {cfg.strategy}\n"
                f"{out_var} = {in_var}.copy()\n"
                f"{out_var}[{self._quote(cfg.column)}] = {out_var}[{self._quote(cfg.column)}].fillna(method={self._quote(method)})"
            )
        elif cfg.strategy in ("mean", "median", "mode"):
            return (
                f"# 填充空值: {cfg.column} ← {cfg.strategy}\n"
                f"{out_var} = {in_var}.copy()\n"
                f"{out_var}[{self._quote(cfg.column)}] = {out_var}[{self._quote(cfg.column)}].fillna("
                f"{in_var}[{self._quote(cfg.column)}].{cfg.strategy}())"
            )
        return f"# 未支持的填充策略: {cfg.strategy}"

    def _gen_drop_duplicates(self, node: IRNode, graph: IRGraph) -> str:
        cfg: DropDuplicatesConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        kwargs: list[str] = []
        if cfg.subset:
            kwargs.append(f"subset={cfg.subset}")
        if cfg.keep == False:
            kwargs.append("keep=False")
        elif cfg.keep != "first":
            kwargs.append(f"keep={self._quote(cfg.keep)}")

        return (
            f"# 去重\n"
            f"{out_var} = {in_var}.drop_duplicates({', '.join(kwargs)})"
        )

    def _gen_rename_column(self, node: IRNode, graph: IRGraph) -> str:
        cfg: RenameColumnConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        return (
            f"# 列重命名: {cfg.columns}\n"
            f"{out_var} = {in_var}.rename(columns={cfg.columns})"
        )

    def _gen_select_columns(self, node: IRNode, graph: IRGraph) -> str:
        cfg: SelectColumnsConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        return (
            f"# 选择列: {cfg.columns}\n"
            f"{out_var} = {in_var}[{cfg.columns}]"
        )

    def _gen_type_convert(self, node: IRNode, graph: IRGraph) -> str:
        cfg: TypeConvertConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        type_map = {
            "int": "int64",
            "float": "float64",
            "str": "str",
            "bool": "bool",
            "datetime": "datetime64[ns]",
        }
        pd_type = type_map.get(cfg.target_type, "str")

        return (
            f"# 类型转换: {cfg.column} → {cfg.target_type}\n"
            f"{out_var} = {in_var}.copy()\n"
            f"{out_var}[{self._quote(cfg.column)}] = {out_var}[{self._quote(cfg.column)}].astype({self._quote(pd_type)})"
        )

    def _gen_sort(self, node: IRNode, graph: IRGraph) -> str:
        cfg: SortConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        columns = [c["column"] for c in cfg.columns]
        ascending = [c.get("ascending", True) for c in cfg.columns]

        return (
            f"# 排序: {columns}\n"
            f"{out_var} = {in_var}.sort_values(by={columns}, ascending={ascending})"
        )

    def _gen_group_agg(self, node: IRNode, graph: IRGraph) -> str:
        cfg: GroupAggConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        agg_map = {a["column"]: a["function"] for a in cfg.aggregations}

        return (
            f"# 分组聚合: group by {cfg.group_columns}, agg={agg_map}\n"
            f"{out_var} = {in_var}.groupby({cfg.group_columns}).agg({agg_map}).reset_index()"
        )

    def _gen_join(self, node: IRNode, graph: IRGraph) -> str:
        cfg: JoinConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        # 查找 right_source 对应的变量
        right_var = self._var_names.get(cfg.right_source, "df_right")
        # 需要先读取右侧数据源
        right_node = graph.nodes.get(cfg.right_source)
        if right_node and right_node.id not in self._var_names:
            # 先为右侧生成变量
            self._assign_var(right_node.id)
            right_var = self._var_names[right_node.id]

        return (
            f"# 连接: {cfg.join_type} join on {cfg.left_on} = {cfg.right_on}\n"
            f"{out_var} = {in_var}.merge({right_var}, how={self._quote(cfg.join_type)}, "
            f"left_on={self._quote(cfg.left_on)}, right_on={self._quote(cfg.right_on)})"
        )

    def _gen_derive_column(self, node: IRNode, graph: IRGraph) -> str:
        cfg: DeriveColumnConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        return (
            f"# 派生列: {cfg.new_column} = {cfg.expression}\n"
            f"{out_var} = {in_var}.copy()\n"
            f"{out_var}[{self._quote(cfg.new_column)}] = {cfg.expression}"
        )

    # --- OUTPUT ---

    def _gen_output_csv(self, node: IRNode, graph: IRGraph) -> str:
        cfg: OutputCsvConfig = node.config
        in_var = self._get_input_var(node, graph)

        kwargs = [f"filepath_or_buffer={self._quote(cfg.file_path)}"]
        if cfg.delimiter and cfg.delimiter != ",":
            kwargs.append(f"sep={self._quote(cfg.delimiter)}")
        kwargs.append("index=False")

        return (
            f"# 输出 CSV: {cfg.file_path}\n"
            f"{in_var}.to_csv({', '.join(kwargs)})"
        )

    def _gen_output_db(self, node: IRNode, graph: IRGraph) -> str:
        cfg: OutputDbConfig = node.config
        in_var = self._get_input_var(node, graph)

        return (
            f"# 输出到数据库: {cfg.table_name}\n"
            f"{in_var}.to_sql("
            f"name={self._quote(cfg.table_name)}, "
            f"con=engine, "
            f"if_exists={self._quote(cfg.if_exists)}, "
            f"index=False)"
        )

    def _gen_output_preview(self, node: IRNode, graph: IRGraph) -> str:
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)
        return (
            f"# 数据预览\n"
            f"{out_var} = {in_var}.head(100)\n"
            f"print({out_var})"
        )
