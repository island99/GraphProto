from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .core import Edge, Graph, Node


Triple = tuple[Any, Any, Any] | list[Any]
EdgeRow = tuple[Any, Any] | tuple[Any, Any, Mapping[str, Any]] | list[Any]


def from_triples(
    triples: Iterable[Triple],
    *,
    node_type: str = "Thing",
    literal_type: str = "Literal",
) -> Graph:
    """Convert RDF-like triples into a graph.

    Triples are interpreted as (subject, predicate, object). String-like
    objects become ordinary nodes. Non-string objects become literal nodes with
    a `value` property so the edge protocol stays graph-shaped.
    """

    graph = Graph()
    for triple in triples:
        if len(triple) != 3:
            raise ValueError(f"Expected triples of length 3, got: {triple!r}")
        subject, predicate, obj = triple
        subject_id = str(subject)
        graph.add_node(Node(subject_id, node_type))

        if isinstance(obj, str):
            object_id = obj
            graph.add_node(Node(object_id, node_type))
        else:
            object_id = f"lit:{len(graph.nodes)}"
            graph.add_node(Node(object_id, literal_type, {"value": obj}))

        graph.add_edge(Edge(subject_id, str(predicate), object_id))
    return graph


def from_edge_list(
    edges: Iterable[EdgeRow],
    *,
    relation: str = "connected_to",
    node_type: str = "Node",
) -> Graph:
    """Convert common edge-list rows into a graph.

    Rows may be `(source, target)` or `(source, target, props)`.
    """

    graph = Graph()
    for row in edges:
        if len(row) not in {2, 3}:
            raise ValueError(f"Expected edge rows of length 2 or 3, got: {row!r}")
        source, target = row[0], row[1]
        props = row[2] if len(row) == 3 else {}
        graph.add_node(Node(str(source), node_type))
        graph.add_node(Node(str(target), node_type))
        graph.add_edge(Edge(str(source), relation, str(target), dict(props)))
    return graph


def from_json_graph(data: Mapping[str, Any]) -> Graph:
    """Convert JSON Graph style data with `nodes` and `edges` arrays."""

    graph = Graph()
    for raw in data.get("nodes", []):
        node_id = raw.get("id")
        node_type = raw.get("type") or raw.get("label") or "Thing"
        props = _without(raw, {"id", "type", "label"})
        graph.add_node(Node(node_id, node_type, props))

    for raw in data.get("edges", []):
        source = raw.get("source", raw.get("from"))
        target = raw.get("target", raw.get("to"))
        relation = raw.get("relation", raw.get("type", raw.get("label", "related_to")))
        props = _without(raw, {"source", "from", "target", "to", "relation", "type", "label"})
        graph.add_edge(Edge(source, relation, target, props))
    return graph


def from_node_link(data: Mapping[str, Any]) -> Graph:
    """Convert NetworkX node-link JSON into a graph."""

    graph = Graph()
    for raw in data.get("nodes", []):
        if isinstance(raw, Mapping):
            node_id = raw.get("id")
            node_type = raw.get("type", "Thing")
            props = _without(raw, {"id", "type"})
            graph.add_node(Node(node_id, node_type, props))
        else:
            graph.add_node(Node(raw))

    for raw in data.get("links", data.get("edges", [])):
        source = raw.get("source")
        target = raw.get("target")
        relation = raw.get("relation", raw.get("type", "related_to"))
        props = _without(raw, {"source", "target", "relation", "type"})
        graph.add_edge(Edge(source, relation, target, props))
    return graph


def _without(data: Mapping[str, Any], keys: set[str]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if key not in keys}
