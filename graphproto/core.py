from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Literal


Scalar = str | int | float | bool | None
Props = dict[str, Scalar]


def _escape(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace("\t", "\\t")
        .replace('"', '\\"')
    )


def _atom(value: Scalar) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if value == "" or any(ch.isspace() or ch in '"=\\' for ch in value):
        return f'"{_escape(value)}"'
    return value


def _props(props: Props) -> str:
    if not props:
        return ""
    return " " + " ".join(f"{key}={_atom(value)}" for key, value in sorted(props.items()))


def _clean_id(value: Any) -> str:
    text = str(value).strip()
    if not text:
        raise ValueError("Graph ids cannot be empty.")
    if any(ch.isspace() for ch in text):
        raise ValueError(f"Graph ids cannot contain whitespace: {text!r}")
    return text


def _clean_type(value: Any, default: str = "Thing") -> str:
    text = str(value or default).strip()
    if not text:
        return default
    if any(ch.isspace() for ch in text):
        raise ValueError(f"Types and relation names cannot contain whitespace: {text!r}")
    return text


def _clean_props(props: dict[str, Any] | None) -> Props:
    if not props:
        return {}
    clean: Props = {}
    for key, value in props.items():
        if value is None or isinstance(value, (str, int, float, bool)):
            clean[str(key)] = value
        else:
            clean[str(key)] = str(value)
    return clean


@dataclass(frozen=True)
class Node:
    id: str
    type: str = "Thing"
    props: Props = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _clean_id(self.id))
        object.__setattr__(self, "type", _clean_type(self.type))
        object.__setattr__(self, "props", _clean_props(self.props))

    def to_line(self) -> str:
        return f"n {self.id} {self.type}{_props(self.props)}"


@dataclass(frozen=True)
class Edge:
    source: str
    relation: str
    target: str
    props: Props = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "source", _clean_id(self.source))
        object.__setattr__(self, "relation", _clean_type(self.relation, "related_to"))
        object.__setattr__(self, "target", _clean_id(self.target))
        object.__setattr__(self, "props", _clean_props(self.props))

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.source, self.relation, self.target)

    def to_line(self) -> str:
        return f"e {self.source} {self.relation} {self.target}{_props(self.props)}"


class Graph:
    def __init__(
        self,
        nodes: Iterable[Node] | None = None,
        edges: Iterable[Edge] | None = None,
    ) -> None:
        self.nodes: dict[str, Node] = {}
        self.edges: dict[tuple[str, str, str], Edge] = {}
        for node in nodes or []:
            self.add_node(node)
        for edge in edges or []:
            self.add_edge(edge)

    def add_node(self, node: Node) -> None:
        self.nodes[node.id] = node

    def add_edge(self, edge: Edge, *, create_missing: bool = True) -> None:
        if create_missing:
            self.nodes.setdefault(edge.source, Node(edge.source))
            self.nodes.setdefault(edge.target, Node(edge.target))
        if edge.source not in self.nodes or edge.target not in self.nodes:
            raise ValueError(f"Edge endpoints must exist: {edge.source} -> {edge.target}")
        self.edges[edge.key] = edge

    def apply_patch(self, patch: Patch) -> None:
        for op in patch.ops:
            if op.target == "n":
                node = _expect_node(op.value)
                if op.kind == "-":
                    self.nodes.pop(node.id, None)
                    self.edges = {
                        key: edge
                        for key, edge in self.edges.items()
                        if edge.source != node.id and edge.target != node.id
                    }
                else:
                    self.add_node(node)
            else:
                edge = _expect_edge(op.value)
                if op.kind == "-":
                    self.edges.pop(edge.key, None)
                else:
                    self.add_edge(edge)

    def validate(self) -> None:
        for edge in self.edges.values():
            if edge.source not in self.nodes:
                raise ValueError(f"Missing source node: {edge.source}")
            if edge.target not in self.nodes:
                raise ValueError(f"Missing target node: {edge.target}")

    def to_protocol(self) -> str:
        self.validate()
        lines = [self.nodes[node_id].to_line() for node_id in sorted(self.nodes)]
        lines.extend(edge.to_line() for edge in sorted(self.edges.values(), key=lambda e: e.key))
        return "\n".join(lines)

    def to_compact_protocol(self, style: str = "v4_meta") -> str:
        self.validate()
        codec = _AliasCodec(self)

        if style == "v2":
            return self._to_grouped_compact_protocol(codec)
        if style == "v3":
            return self._to_table_compact_protocol(codec)
        if style == "v4":
            return self._to_tuple_compact_protocol(codec)
        if style == "v4_meta":
            return self._with_meta(self._to_tuple_compact_protocol(codec))
        if style == "v5":
            return self._to_named_prop_compact_protocol()
        if style == "schema_table":
            return self._to_schema_table_protocol()
        if style != "v1":
            raise ValueError(f"Unknown compact style: {style}")

        lines = [codec.legend_line()]

        for node_type in sorted({node.type for node in self.nodes.values()}):
            chunks = []
            for node in sorted((node for node in self.nodes.values() if node.type == node_type), key=lambda n: n.id):
                chunks.append(f"{node.id}{codec.compact_props(node.props)}")
            lines.append(f"N {codec.alias(node_type)}:{','.join(chunks)}")

        for relation in sorted({edge.relation for edge in self.edges.values()}):
            chunks = []
            edges = sorted(
                (edge for edge in self.edges.values() if edge.relation == relation),
                key=lambda edge: edge.key,
            )
            for edge in edges:
                prop_text = codec.compact_props(edge.props)
                chunks.append(f"{edge.source}>{edge.target}{prop_text}")
            lines.append(f"E {codec.alias(relation)}:{','.join(chunks)}")

        return "\n".join(line for line in lines if line)

    def _to_grouped_compact_protocol(self, codec: _AliasCodec) -> str:
        lines = [codec.legend_line().replace("T ", "@")]
        for node_type in sorted({node.type for node in self.nodes.values()}):
            chunks = []
            for node in sorted((node for node in self.nodes.values() if node.type == node_type), key=lambda n: n.id):
                chunks.append(f"{node.id}{codec.compact_props(node.props, eq='')}")
            lines.append(f"{codec.alias(node_type)}{{{';'.join(chunks)}}}")

        for relation in sorted({edge.relation for edge in self.edges.values()}):
            chunks = []
            edges = sorted(
                (edge for edge in self.edges.values() if edge.relation == relation),
                key=lambda edge: edge.key,
            )
            for edge in edges:
                chunks.append(f"{edge.source}>{edge.target}{codec.compact_props(edge.props, eq='')}")
            lines.append(f"{codec.alias(relation)}{{{';'.join(chunks)}}}")
        return "\n".join(lines)

    def _to_table_compact_protocol(self, codec: _AliasCodec) -> str:
        lines = [codec.legend_line()]
        for node_type in sorted({node.type for node in self.nodes.values()}):
            nodes = sorted((node for node in self.nodes.values() if node.type == node_type), key=lambda n: n.id)
            prop_keys = sorted({key for node in nodes for key in node.props})
            if prop_keys:
                header = ",".join(["id", *[codec.alias(key) for key in prop_keys]])
                rows = ["|".join([node.id, *[_atom(node.props.get(key)) for key in prop_keys]]) for node in nodes]
                lines.append(f"N {codec.alias(node_type)} {header}:{';'.join(rows)}")
            else:
                lines.append(f"N {codec.alias(node_type)} id:{','.join(node.id for node in nodes)}")

        for relation in sorted({edge.relation for edge in self.edges.values()}):
            edges = sorted(
                (edge for edge in self.edges.values() if edge.relation == relation),
                key=lambda edge: edge.key,
            )
            prop_keys = sorted({key for edge in edges for key in edge.props})
            header = ",".join(["src", "dst", *[codec.alias(key) for key in prop_keys]])
            rows = [
                "|".join([edge.source, edge.target, *[_atom(edge.props.get(key)) for key in prop_keys]])
                for edge in edges
            ]
            lines.append(f"E {codec.alias(relation)} {header}:{';'.join(rows)}")
        return "\n".join(lines)

    def _to_tuple_compact_protocol(self, codec: _AliasCodec) -> str:
        lines = [codec.legend_line()]
        for node_type in sorted({node.type for node in self.nodes.values()}):
            nodes = sorted((node for node in self.nodes.values() if node.type == node_type), key=lambda n: n.id)
            prop_keys = sorted({key for node in nodes for key in node.props})
            if prop_keys:
                header = ",".join(["id", *[codec.alias(key) for key in prop_keys]])
                rows = [
                    "(" + ",".join([node.id, *[_atom(node.props.get(key)) for key in prop_keys]]) + ")"
                    for node in nodes
                ]
                lines.append(f"N {codec.alias(node_type)}({header})={','.join(rows)}")
            else:
                lines.append(f"N {codec.alias(node_type)}={','.join(node.id for node in nodes)}")

        for relation in sorted({edge.relation for edge in self.edges.values()}):
            edges = sorted(
                (edge for edge in self.edges.values() if edge.relation == relation),
                key=lambda edge: edge.key,
            )
            prop_keys = sorted({key for edge in edges for key in edge.props})
            header = ",".join(["src", "dst", *[codec.alias(key) for key in prop_keys]])
            rows = [
                "(" + ",".join([edge.source, edge.target, *[_atom(edge.props.get(key)) for key in prop_keys]]) + ")"
                for edge in edges
            ]
            lines.append(f"E {codec.alias(relation)}({header})={','.join(rows)}")
        return "\n".join(lines)

    def _to_named_prop_compact_protocol(self) -> str:
        term_codec = _AliasCodec.from_terms(
            sorted({node.type for node in self.nodes.values()} | {edge.relation for edge in self.edges.values()})
        )
        lines = [term_codec.legend_line()]
        for node_type in sorted({node.type for node in self.nodes.values()}):
            chunks = []
            for node in sorted((node for node in self.nodes.values() if node.type == node_type), key=lambda n: n.id):
                chunks.append(f"{node.id}{_props_bracket(node.props)}")
            lines.append(f"N {term_codec.alias(node_type)}:{','.join(chunks)}")

        for relation in sorted({edge.relation for edge in self.edges.values()}):
            chunks = []
            edges = sorted(
                (edge for edge in self.edges.values() if edge.relation == relation),
                key=lambda edge: edge.key,
            )
            for edge in edges:
                chunks.append(f"{edge.source}>{edge.target}{_props_bracket(edge.props)}")
            lines.append(f"E {term_codec.alias(relation)}:{','.join(chunks)}")
        return "\n".join(lines)

    def _with_meta(self, body: str) -> str:
        directed = "true"
        node_types = ",".join(sorted({node.type for node in self.nodes.values()}))
        relations = ",".join(sorted({edge.relation for edge in self.edges.values()}))
        meta = (
            f"M nodes={len(self.nodes)} edges={len(self.edges)} directed={directed} "
            f"node_types={node_types} relations={relations}"
        )
        hint = "H T=aliases; N=node table; E=edge table; src,dst=edge endpoints"
        return "\n".join([meta, hint, body])

    def _to_schema_table_protocol(self) -> str:
        lines = [
            f"M nodes={len(self.nodes)} edges={len(self.edges)} directed=true",
        ]

        for node_type in sorted({node.type for node in self.nodes.values()}):
            nodes = sorted((node for node in self.nodes.values() if node.type == node_type), key=lambda n: n.id)
            prop_keys = sorted({key for node in nodes for key in node.props})
            schema = ",".join(["id", *prop_keys])
            rows = [
                "(" + ",".join([node.id, *[_atom(node.props.get(key)) for key in prop_keys]]) + ")"
                for node in nodes
            ]
            lines.append(f"NODE {node_type}({schema})={','.join(rows)}")

        for relation in sorted({edge.relation for edge in self.edges.values()}):
            edges = sorted(
                (edge for edge in self.edges.values() if edge.relation == relation),
                key=lambda edge: edge.key,
            )
            prop_keys = sorted({key for edge in edges for key in edge.props})
            schema = ",".join(["src", "dst", *prop_keys])
            rows = [
                "(" + ",".join([edge.source, edge.target, *[_atom(edge.props.get(key)) for key in prop_keys]]) + ")"
                for edge in edges
            ]
            lines.append(f"EDGE {relation}({schema})={','.join(rows)}")
        return "\n".join(lines)


PatchKind = Literal["+", "~", "-"]
PatchTarget = Literal["n", "e"]


@dataclass(frozen=True)
class PatchOp:
    kind: PatchKind
    target: PatchTarget
    value: Node | Edge

    def to_line(self) -> str:
        if self.kind == "-":
            if isinstance(self.value, Node):
                return f"- n {self.value.id}"
            return f"- e {self.value.source} {self.value.relation} {self.value.target}"
        return f"{self.kind} {self.value.to_line()}"


@dataclass
class Patch:
    ops: list[PatchOp] = field(default_factory=list)

    def add_node(self, node: Node) -> None:
        self.ops.append(PatchOp("+", "n", node))

    def update_node(self, node: Node) -> None:
        self.ops.append(PatchOp("~", "n", node))

    def delete_node(self, node_id: str) -> None:
        self.ops.append(PatchOp("-", "n", Node(node_id)))

    def add_edge(self, edge: Edge) -> None:
        self.ops.append(PatchOp("+", "e", edge))

    def update_edge(self, edge: Edge) -> None:
        self.ops.append(PatchOp("~", "e", edge))

    def delete_edge(self, source: str, relation: str, target: str) -> None:
        self.ops.append(PatchOp("-", "e", Edge(source, relation, target)))

    def to_protocol(self) -> str:
        return "\n".join(op.to_line() for op in self.ops)


def _expect_node(value: Node | Edge) -> Node:
    if not isinstance(value, Node):
        raise TypeError("Expected a node patch operation.")
    return value


def _expect_edge(value: Node | Edge) -> Edge:
    if not isinstance(value, Edge):
        raise TypeError("Expected an edge patch operation.")
    return value


class _AliasCodec:
    def __init__(self, graph: Graph) -> None:
        terms = sorted(
            {node.type for node in graph.nodes.values()}
            | {edge.relation for edge in graph.edges.values()}
            | {key for edge in graph.edges.values() for key in edge.props}
            | {key for node in graph.nodes.values() for key in node.props}
        )
        self.aliases = {term: self._make_alias(index) for index, term in enumerate(terms)}

    @classmethod
    def from_terms(cls, terms: list[str]) -> _AliasCodec:
        codec = cls.__new__(cls)
        codec.aliases = {term: cls._make_alias(index) for index, term in enumerate(terms)}
        return codec

    def alias(self, term: str) -> str:
        return self.aliases[term]

    def legend_line(self) -> str:
        pairs = [f"{alias}={term}" for term, alias in sorted(self.aliases.items(), key=lambda item: item[1])]
        return "T " + " ".join(pairs)

    def compact_props(self, props: Props, *, eq: str = "=") -> str:
        if not props:
            return ""
        body = ",".join(f"{self.alias(key)}{eq}{_atom(value)}" for key, value in sorted(props.items()))
        return f"[{body}]"

    @staticmethod
    def _make_alias(index: int) -> str:
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        if index < len(alphabet):
            return alphabet[index]
        return f"_{index}"


def _props_bracket(props: Props) -> str:
    if not props:
        return ""
    body = ",".join(f"{key}={_atom(value)}" for key, value in sorted(props.items()))
    return f"[{body}]"
