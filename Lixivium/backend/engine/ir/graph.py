"""
操作图（IR Graph）
- 管理系统所有的 IR 节点和边
- 提供拓扑排序以确定执行顺序
- 图验证（检测循环依赖、孤立节点等）
"""

from __future__ import annotations

import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional


# ------------------------------------------------------------
# 节点类型定义
# ------------------------------------------------------------

class NodeCategory(Enum):
    SOURCE = "source"
    TRANSFORM = "transform"
    OUTPUT = "output"


@dataclass
class NodeConfig:
    """节点配置基类"""
    comment: str = ""


@dataclass
class InputCsvConfig(NodeConfig):
    file_path: str = ""
    delimiter: str = ","
    has_header: bool = True
    encoding: str = "utf-8"


@dataclass
class InputDbConfig(NodeConfig):
    connection_string: str = ""
    query: str = ""


@dataclass
class FilterConfig(NodeConfig):
    column: str = ""
    operator: str = "=="  # ==, !=, >, <, >=, <=, in, not_in, contains, matches
    value: str = ""


@dataclass
class DropNaConfig(NodeConfig):
    how: str = "any"      # any | all
    subset: list[str] = field(default_factory=list)


@dataclass
class FillNaConfig(NodeConfig):
    column: str = ""
    value: str = ""
    strategy: str = "value"  # value | mean | median | mode | ffill | bfill


@dataclass
class DropDuplicatesConfig(NodeConfig):
    subset: list[str] = field(default_factory=list)
    keep: str = "first"   # first | last | False


@dataclass
class RenameColumnConfig(NodeConfig):
    columns: dict[str, str] = field(default_factory=dict)


@dataclass
class SelectColumnsConfig(NodeConfig):
    columns: list[str] = field(default_factory=list)


@dataclass
class TypeConvertConfig(NodeConfig):
    column: str = ""
    target_type: str = "str"  # int | float | str | bool | datetime


@dataclass
class SortConfig(NodeConfig):
    columns: list[dict] = field(default_factory=list)
    # [{"column": "name", "ascending": True}]


@dataclass
class GroupAggConfig(NodeConfig):
    group_columns: list[str] = field(default_factory=list)
    aggregations: list[dict] = field(default_factory=list)
    # [{"column": "amount", "function": "sum"}]


@dataclass
class JoinConfig(NodeConfig):
    join_type: str = "inner"  # left | right | inner | outer
    left_on: str = ""
    right_on: str = ""
    right_source: str = ""


@dataclass
class DeriveColumnConfig(NodeConfig):
    new_column: str = ""
    expression: str = ""


@dataclass
class OutputCsvConfig(NodeConfig):
    file_path: str = ""
    delimiter: str = ","


@dataclass
class OutputDbConfig(NodeConfig):
    connection_string: str = ""
    table_name: str = ""
    if_exists: str = "replace"


# ------------------------------------------------------------
# IR 节点
# ------------------------------------------------------------

@dataclass
class IRNode:
    """单个 IR 节点"""
    id: str
    type: str                     # 节点类型字符串
    label: str
    category: NodeCategory
    config: NodeConfig
    position: tuple[float, float] = (0, 0)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "label": self.label,
            "category": self.category.value,
            "config": self._config_to_dict(),
            "position": {"x": self.position[0], "y": self.position[1]},
        }

    def _config_to_dict(self) -> dict:
        """将 dataclass config 转为 dict"""
        import dataclasses
        result = {}
        for f in dataclasses.fields(self.config):
            result[f.name] = getattr(self.config, f.name)
        return result


# ------------------------------------------------------------
# IR 边
# ------------------------------------------------------------

@dataclass
class IREdge:
    """连接两个节点的边"""
    id: str
    source: str       # 源节点 id
    target: str       # 目标节点 id
    source_handle: str = ""
    target_handle: str = ""


# ------------------------------------------------------------
# 节点工厂
# ------------------------------------------------------------

# type -> (category, config_class, default_label) 映射
_NODE_REGISTRY: dict[str, tuple[NodeCategory, type, str]] = {
    "input_csv":          (NodeCategory.SOURCE,    InputCsvConfig,          "CSV 输入"),
    "input_db":           (NodeCategory.SOURCE,    InputDbConfig,           "数据库输入"),
    "filter":             (NodeCategory.TRANSFORM, FilterConfig,            "过滤行"),
    "drop_na":            (NodeCategory.TRANSFORM, DropNaConfig,            "删除空值"),
    "fill_na":            (NodeCategory.TRANSFORM, FillNaConfig,            "填充空值"),
    "drop_duplicates":    (NodeCategory.TRANSFORM, DropDuplicatesConfig,    "去重"),
    "rename_column":      (NodeCategory.TRANSFORM, RenameColumnConfig,      "列重命名"),
    "select_columns":     (NodeCategory.TRANSFORM, SelectColumnsConfig,     "选择列"),
    "type_convert":       (NodeCategory.TRANSFORM, TypeConvertConfig,       "类型转换"),
    "sort":               (NodeCategory.TRANSFORM, SortConfig,              "排序"),
    "group_agg":          (NodeCategory.TRANSFORM, GroupAggConfig,          "分组聚合"),
    "join":               (NodeCategory.TRANSFORM, JoinConfig,              "连接"),
    "derive_column":      (NodeCategory.TRANSFORM, DeriveColumnConfig,      "派生列"),
    "output_csv":         (NodeCategory.OUTPUT,    OutputCsvConfig,         "CSV 输出"),
    "output_db":          (NodeCategory.OUTPUT,    OutputDbConfig,          "数据库输出"),
    "output_preview":     (NodeCategory.OUTPUT,    NodeConfig,              "数据预览"),
}


def create_node(node_type: str, node_id: str = None, **kwargs) -> IRNode:
    """工厂方法：创建 IR 节点"""
    if node_type not in _NODE_REGISTRY:
        raise ValueError(f"未知节点类型: {node_type}")

    category, config_cls, default_label = _NODE_REGISTRY[node_type]

    # 只保留 config dataclass 中存在的字段
    import dataclasses
    valid_fields = {f.name for f in dataclasses.fields(config_cls)}
    filtered_kwargs = {k: v for k, v in kwargs.items() if k in valid_fields}

    config = config_cls(**filtered_kwargs)

    return IRNode(
        id=node_id or str(uuid.uuid4())[:8],
        type=node_type,
        label=kwargs.get("label", default_label),
        category=category,
        config=config,
        position=kwargs.get("position", (0, 0)),
    )


def get_node_registry() -> dict:
    """返回节点注册表（供前端使用）"""
    return {
        node_type: {
            "category": category.value,
            "label": label,
        }
        for node_type, (category, _, label) in _NODE_REGISTRY.items()
    }


# ------------------------------------------------------------
# 操作图
# ------------------------------------------------------------

@dataclass
class IRGraph:
    """操作图：包含节点集合和边集合"""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = "Untitled Workflow"
    nodes: dict[str, IRNode] = field(default_factory=dict)
    edges: list[IREdge] = field(default_factory=list)

    # ---------- 节点操作 ----------

    def add_node(self, node: IRNode) -> IRNode:
        if node.id in self.nodes:
            raise ValueError(f"节点 ID 重复: {node.id}")
        self.nodes[node.id] = node
        return node

    def remove_node(self, node_id: str):
        if node_id not in self.nodes:
            raise KeyError(f"节点不存在: {node_id}")
        del self.nodes[node_id]
        # 同时删除相关边
        self.edges = [
            e for e in self.edges
            if e.source != node_id and e.target != node_id
        ]

    def get_node(self, node_id: str) -> IRNode:
        return self.nodes[node_id]

    # ---------- 边操作 ----------

    def add_edge(self, source: str, target: str) -> IREdge:
        if source not in self.nodes:
            raise KeyError(f"源节点不存在: {source}")
        if target not in self.nodes:
            raise KeyError(f"目标节点不存在: {target}")

        edge = IREdge(
            id=str(uuid.uuid4())[:8],
            source=source,
            target=target,
        )
        self.edges.append(edge)
        return edge

    def remove_edge(self, edge_id: str):
        self.edges = [e for e in self.edges if e.id != edge_id]

    # ---------- 遍历 ----------

    def get_source_nodes(self) -> list[IRNode]:
        """获取所有数据源节点"""
        return [
            n for n in self.nodes.values()
            if n.category == NodeCategory.SOURCE
        ]

    def get_output_nodes(self) -> list[IRNode]:
        """获取所有输出节点"""
        return [
            n for n in self.nodes.values()
            if n.category == NodeCategory.OUTPUT
        ]

    def get_successors(self, node_id: str) -> list[IRNode]:
        """获取某节点的直接后继"""
        target_ids = [e.target for e in self.edges if e.source == node_id]
        return [self.nodes[tid] for tid in target_ids if tid in self.nodes]

    def get_predecessors(self, node_id: str) -> list[IRNode]:
        """获取某节点的直接前驱"""
        source_ids = [e.source for e in self.edges if e.target == node_id]
        return [self.nodes[sid] for sid in source_ids if sid in self.nodes]

    # ---------- 拓扑排序 ----------

    def topological_sort(self) -> list[IRNode]:
        """
        对操作图进行拓扑排序，返回执行顺序。
        从 SOURCE 节点开始，到 OUTPUT 节点结束。
        """
        # 构建邻接表和入度
        in_degree: dict[str, int] = {nid: 0 for nid in self.nodes}
        adjacency: dict[str, list[str]] = {nid: [] for nid in self.nodes}

        for edge in self.edges:
            if edge.source in adjacency and edge.target in in_degree:
                adjacency[edge.source].append(edge.target)
                in_degree[edge.target] += 1

        # Kahn 算法
        queue: deque[str] = deque(
            nid for nid, deg in in_degree.items() if deg == 0
        )
        result: list[IRNode] = []

        while queue:
            nid = queue.popleft()
            result.append(self.nodes[nid])
            for successor_id in adjacency[nid]:
                in_degree[successor_id] -= 1
                if in_degree[successor_id] == 0:
                    queue.append(successor_id)

        if len(result) != len(self.nodes):
            raise ValueError("图中存在循环依赖，无法拓扑排序")

        return result

    # ---------- 验证 ----------

    def validate(self) -> list[str]:
        """验证图的合法性，返回错误信息列表"""
        errors: list[str] = []

        # 必须有至少一个 SOURCE 节点
        if not self.get_source_nodes():
            errors.append("图中缺少数据源节点")

        # 必须有至少一个 OUTPUT 节点
        if not self.get_output_nodes():
            errors.append("图中缺少输出节点")

        # 检查循环
        try:
            self.topological_sort()
        except ValueError as e:
            errors.append(str(e))

        # 检查孤立节点（既不是 source 也不是 output，且没有边连接）
        connected_ids: set[str] = set()
        for edge in self.edges:
            connected_ids.add(edge.source)
            connected_ids.add(edge.target)

        for node in self.nodes.values():
            if node.category == NodeCategory.TRANSFORM and node.id not in connected_ids:
                errors.append(f"变换节点 '{node.label}' ({node.id}) 孤立，未连接到任何边")

        # 检查 SOURCE 节点是否有后继
        for src in self.get_source_nodes():
            succ = self.get_successors(src.id)
            if not succ:
                errors.append(f"数据源节点 '{src.label}' 没有下游连接")

        return errors

    # ---------- 序列化 ----------

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "nodes": [n.to_dict() for n in self.nodes.values()],
            "edges": [
                {
                    "id": e.id,
                    "source": e.source,
                    "target": e.target,
                    "sourceHandle": e.source_handle,
                    "targetHandle": e.target_handle,
                }
                for e in self.edges
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "IRGraph":
        """从字典反序列化"""
        graph = cls(id=data.get("id", str(uuid.uuid4())[:8]),
                     name=data.get("name", "Untitled"))

        for nd in data.get("nodes", []):
            node = create_node(
                node_type=nd["type"],
                node_id=nd["id"],
                label=nd.get("label", ""),
                position=(nd.get("position", {}).get("x", 0),
                           nd.get("position", {}).get("y", 0)),
                **nd.get("config", {}),
            )
            graph.add_node(node)

        for ed in data.get("edges", []):
            graph.add_edge(ed["source"], ed["target"])

        return graph
