"""
PySpark 代码生成器
将 IR Graph 翻译为 PySpark DataFrame API 代码
"""

from engine.ir.graph import (
    IRGraph, IRNode, NodeCategory,
    FilterConfig, DropNaConfig, FillNaConfig, DropDuplicatesConfig,
    RenameColumnConfig, SelectColumnsConfig, TypeConvertConfig,
    SortConfig, GroupAggConfig, JoinConfig, DeriveColumnConfig,
    InputCsvConfig, InputDbConfig, OutputCsvConfig, OutputDbConfig,
)

from pyspark.sql import functions as F  # 仅在生成注释中使用


_OP_MAP = {
    "==": "==",
    "!=": "!=",
    ">": ">",
    "<": "<",
    ">=": ">=",
    "<=": "<=",
}


class PySparkCodeGenerator:
    """从 IR Graph 生成 PySpark 代码"""

    def __init__(self):
        self._var_counter = 0
        self._var_names: dict[str, str] = {}

    def generate(self, graph: IRGraph) -> str:
        try:
            sorted_nodes = graph.topological_sort()
        except ValueError as e:
            return f"# 错误: {e}"

        lines: list[str] = []
        lines.append("# ========================================")
        lines.append("# Auto-generated PySpark script by Lixivium")
        lines.append(f"# Workflow: {graph.name}")
        lines.append("# ========================================")
        lines.append("")
        lines.append("from pyspark.sql import SparkSession")
        lines.append("from pyspark.sql import functions as F")
        lines.append("from pyspark.sql.types import *")
        lines.append("")
        lines.append("spark = SparkSession.builder.appName('Lixivium').getOrCreate()")
        lines.append("")

        for node in sorted_nodes:
            code = self._generate_node(node, graph)
            if code:
                lines.append(code)
                lines.append("")

        lines.append("# === 执行完毕 ===")
        lines.append("spark.stop()")
        return "\n".join(lines)

    # ----------------------------------------------------------------

    def _generate_node(self, node: IRNode, graph: IRGraph) -> str:
        method_name = f"_gen_{node.type}"
        if hasattr(self, method_name):
            return getattr(self, method_name)(node, graph)
        return f"# 未实现的节点类型: {node.type}"

    def _assign_var(self, node_id: str) -> str:
        if node_id not in self._var_names:
            self._var_counter += 1
            self._var_names[node_id] = f"df_{self._var_counter}"
        return self._var_names[node_id]

    def _get_input_var(self, node: IRNode, graph: IRGraph) -> str:
        preds = graph.get_predecessors(node.id)
        if preds and preds[0].id in self._var_names:
            return self._var_names[preds[0].id]
        return "df_0"

    def _quote(self, s: str) -> str:
        return repr(s)

    # --- SOURCE ---

    def _gen_input_csv(self, node: IRNode, _graph: IRGraph) -> str:
        cfg: InputCsvConfig = node.config
        var = self._assign_var(node.id)
        opts = [f"header={str(cfg.has_header).lower()}"]
        if cfg.delimiter and cfg.delimiter != ",":
            opts.append(f"sep={self._quote(cfg.delimiter)}")
        return (
            f"# 读取 CSV: {cfg.file_path}\n"
            f"{var} = spark.read.options({', '.join(opts)}).csv({self._quote(cfg.file_path)})"
        )

    def _gen_input_db(self, node: IRNode, _graph: IRGraph) -> str:
        cfg: InputDbConfig = node.config
        var = self._assign_var(node.id)
        return (
            f"# 从数据库读取\n"
            f"{var} = spark.read \\\n"
            f"    .format('jdbc') \\\n"
            f"    .option('url', {self._quote(cfg.connection_string)}) \\\n"
            f"    .option('query', {self._quote(cfg.query)}) \\\n"
            f"    .load()"
        )

    # --- TRANSFORM ---

    def _gen_filter(self, node: IRNode, graph: IRGraph) -> str:
        cfg: FilterConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        if cfg.operator == "in":
            vals = [self._quote(v.strip()) for v in cfg.value.split(",")]
            cond = f"F.col({self._quote(cfg.column)}).isin([{', '.join(vals)}])"
        elif cfg.operator == "not_in":
            vals = [self._quote(v.strip()) for v in cfg.value.split(",")]
            cond = f"~F.col({self._quote(cfg.column)}).isin([{', '.join(vals)}])"
        elif cfg.operator == "contains":
            cond = f"F.col({self._quote(cfg.column)}).contains({self._quote(cfg.value)})"
        elif cfg.operator == "matches":
            cond = f"F.col({self._quote(cfg.column)}).rlike({self._quote(cfg.value)})"
        else:
            cond = f"F.col({self._quote(cfg.column)}) {cfg.operator} {self._quote(cfg.value)}"

        return (
            f"# 过滤: {cfg.column} {cfg.operator} {cfg.value}\n"
            f"{out_var} = {in_var}.filter({cond})"
        )

    def _gen_drop_na(self, node: IRNode, graph: IRGraph) -> str:
        cfg: DropNaConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        if cfg.subset:
            return (
                f"# 删除空值: subset={cfg.subset}, how={cfg.how}\n"
                f"{out_var} = {in_var}.dropna(how={self._quote(cfg.how)}, subset={cfg.subset})"
            )
        return (
            f"# 删除空值: how={cfg.how}\n"
            f"{out_var} = {in_var}.dropna(how={self._quote(cfg.how)})"
        )

    def _gen_fill_na(self, node: IRNode, graph: IRGraph) -> str:
        cfg: FillNaConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        if cfg.strategy == "value":
            return (
                f"# 填充空值: {cfg.column} ← {cfg.value}\n"
                f"{out_var} = {in_var}.fillna({self._quote(cfg.value)}, subset=[{self._quote(cfg.column)}])"
            )
        # 其他策略需要计算
        return (
            f"# 填充空值: {cfg.column} ← {cfg.strategy}\n"
            f"{out_var} = {in_var}.fillna("
            f"{in_var}.select(F.{cfg.strategy}({self._quote(cfg.column)})).collect()[0][0],"
            f" subset=[{self._quote(cfg.column)}])"
        )

    def _gen_drop_duplicates(self, node: IRNode, graph: IRGraph) -> str:
        cfg: DropDuplicatesConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        if cfg.subset:
            return (
                f"# 去重: {cfg.subset}\n"
                f"{out_var} = {in_var}.dropDuplicates({cfg.subset})"
            )
        return (
            f"# 去重（全部列）\n"
            f"{out_var} = {in_var}.dropDuplicates()"
        )

    def _gen_rename_column(self, node: IRNode, graph: IRGraph) -> str:
        cfg: RenameColumnConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        lines = [f"# 列重命名: {cfg.columns}"]
        lines.append(f"{out_var} = {in_var}")
        for old, new in cfg.columns.items():
            lines.append(
                f"{out_var} = {out_var}.withColumnRenamed({self._quote(old)}, {self._quote(new)})"
            )
        return "\n".join(lines)

    def _gen_select_columns(self, node: IRNode, graph: IRGraph) -> str:
        cfg: SelectColumnsConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)
        cols = ", ".join(f"F.col({self._quote(c)})" for c in cfg.columns)
        return (
            f"# 选择列: {cfg.columns}\n"
            f"{out_var} = {in_var}.select({cols})"
        )

    def _gen_type_convert(self, node: IRNode, graph: IRGraph) -> str:
        cfg: TypeConvertConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        type_map = {
            "int": "IntegerType()",
            "float": "DoubleType()",
            "str": "StringType()",
            "bool": "BooleanType()",
            "datetime": "TimestampType()",
        }
        spark_type = type_map.get(cfg.target_type, "StringType()")

        return (
            f"# 类型转换: {cfg.column} → {cfg.target_type}\n"
            f"{out_var} = {in_var}.withColumn("
            f"{self._quote(cfg.column)}, "
            f"F.col({self._quote(cfg.column)}).cast({spark_type}))"
        )

    def _gen_sort(self, node: IRNode, graph: IRGraph) -> str:
        cfg: SortConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        sort_cols = ", ".join(
            f"F.col({self._quote(c['column'])}).{'asc' if c.get('ascending', True) else 'desc'}()"
            for c in cfg.columns
        )
        return (
            f"# 排序\n"
            f"{out_var} = {in_var}.orderBy({sort_cols})"
        )

    def _gen_group_agg(self, node: IRNode, graph: IRGraph) -> str:
        cfg: GroupAggConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)

        group_cols = ", ".join(f"F.col({self._quote(c)})" for c in cfg.group_columns)
        agg_exprs = ", ".join(
            f"F.{a['function']}(F.col({self._quote(a['column'])}))"
            f".alias({self._quote(f'{a['function']}_{a['column']}')})"
            for a in cfg.aggregations
        )

        return (
            f"# 分组聚合\n"
            f"{out_var} = {in_var}.groupBy({group_cols}).agg({agg_exprs})"
        )

    def _gen_join(self, node: IRNode, graph: IRGraph) -> str:
        cfg: JoinConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)
        right_var = self._var_names.get(cfg.right_source, "df_right")

        join_type = cfg.join_type
        if join_type == "outer":
            join_type = "full_outer"

        return (
            f"# 连接: {cfg.join_type} join\n"
            f"{out_var} = {in_var}.join({right_var}, "
            f"{in_var}.{cfg.left_on} == {right_var}.{cfg.right_on}, "
            f"{self._quote(join_type)})"
        )

    def _gen_derive_column(self, node: IRNode, graph: IRGraph) -> str:
        cfg: DeriveColumnConfig = node.config
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)
        return (
            f"# 派生列: {cfg.new_column} = {cfg.expression}\n"
            f"{out_var} = {in_var}.withColumn("
            f"{self._quote(cfg.new_column)}, F.expr({self._quote(cfg.expression)}))"
        )

    # --- OUTPUT ---

    def _gen_output_csv(self, node: IRNode, graph: IRGraph) -> str:
        cfg: OutputCsvConfig = node.config
        in_var = self._get_input_var(node, graph)

        opts = ["header=True"]
        if cfg.delimiter and cfg.delimiter != ",":
            opts.append(f"sep={self._quote(cfg.delimiter)}")

        return (
            f"# 输出 CSV: {cfg.file_path}\n"
            f"{in_var}.write.options({', '.join(opts)}).csv({self._quote(cfg.file_path)})"
        )

    def _gen_output_db(self, node: IRNode, graph: IRGraph) -> str:
        cfg: OutputDbConfig = node.config
        in_var = self._get_input_var(node, graph)
        return (
            f"# 输出到数据库: {cfg.table_name}\n"
            f"{in_var}.write \\\n"
            f"    .format('jdbc') \\\n"
            f"    .option('url', {self._quote(cfg.connection_string)}) \\\n"
            f"    .option('dbtable', {self._quote(cfg.table_name)}) \\\n"
            f"    .mode({self._quote(cfg.if_exists)}) \\\n"
            f"    .save()"
        )

    def _gen_output_preview(self, node: IRNode, graph: IRGraph) -> str:
        in_var = self._get_input_var(node, graph)
        out_var = self._assign_var(node.id)
        return (
            f"# 数据预览\n"
            f"{out_var} = {in_var}.limit(100)\n"
            f"{out_var}.show(truncate=False)"
        )
