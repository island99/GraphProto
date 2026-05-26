from __future__ import annotations

import csv
import re
import shlex
from io import StringIO

from .core import Edge, Graph, Node, Scalar


def parse_readable(text: str) -> Graph:
    graph = Graph()
    pending_edges: list[Edge] = []
    for raw_line in _clean_lines(text):
        parts = shlex.split(raw_line)
        if not parts:
            continue
        if parts[0] == "n":
            if len(parts) < 3:
                raise ValueError(f"Invalid node line: {raw_line!r}")
            graph.add_node(Node(parts[1], parts[2], _parse_props(parts[3:])))
        elif parts[0] == "e":
            if len(parts) < 4:
                raise ValueError(f"Invalid edge line: {raw_line!r}")
            pending_edges.append(Edge(parts[1], parts[2], parts[3], _parse_props(parts[4:])))
        else:
            raise ValueError(f"Unknown readable GraphWire line: {raw_line!r}")

    for edge in pending_edges:
        graph.add_edge(edge, create_missing=False)
    return graph


def parse_schema_table(text: str) -> Graph:
    graph = Graph()
    pending_edges: list[Edge] = []
    for line in _clean_lines(text):
        if line.startswith("M "):
            continue
        if line.startswith("NODE "):
            node_type, columns, rows = _parse_table_line(line, "NODE")
            if not columns or columns[0] != "id":
                raise ValueError(f"NODE table must start with id column: {line!r}")
            for row in rows:
                if len(row) != len(columns):
                    raise ValueError(f"NODE row length mismatch: {line!r}")
                props = {key: _parse_scalar(value) for key, value in zip(columns[1:], row[1:])}
                graph.add_node(Node(row[0], node_type, props))
        elif line.startswith("EDGE "):
            relation, columns, rows = _parse_table_line(line, "EDGE")
            if len(columns) < 2 or columns[:2] != ["src", "dst"]:
                raise ValueError(f"EDGE table must start with src,dst columns: {line!r}")
            for row in rows:
                if len(row) != len(columns):
                    raise ValueError(f"EDGE row length mismatch: {line!r}")
                props = {key: _parse_scalar(value) for key, value in zip(columns[2:], row[2:])}
                pending_edges.append(Edge(row[0], relation, row[1], props))
        else:
            raise ValueError(f"Unknown schema-table line: {line!r}")

    for edge in pending_edges:
        graph.add_edge(edge, create_missing=False)
    return graph


def graphs_equal(left: Graph, right: Graph) -> bool:
    return _graph_signature(left) == _graph_signature(right)


def graph_diff(left: Graph, right: Graph) -> list[str]:
    left_sig = _graph_signature(left)
    right_sig = _graph_signature(right)
    diff = []
    if left_sig["nodes"] != right_sig["nodes"]:
        diff.append("nodes differ")
    if left_sig["edges"] != right_sig["edges"]:
        diff.append("edges differ")
    return diff


def _clean_lines(text: str) -> list[str]:
    lines = []
    in_graph = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("```"):
            continue
        if line == "Updated graph:":
            in_graph = True
            continue
        if line.startswith(("n ", "e ", "M ", "NODE ", "EDGE ")):
            in_graph = True
        if in_graph:
            lines.append(line)
    return lines


def _parse_props(tokens: list[str]) -> dict[str, Scalar]:
    props: dict[str, Scalar] = {}
    for token in tokens:
        if "=" not in token:
            raise ValueError(f"Invalid property token: {token!r}")
        key, value = token.split("=", 1)
        props[key] = _parse_scalar(value)
    return props


def _parse_scalar(value: str) -> Scalar:
    if value == "null":
        return None
    if value == "true":
        return True
    if value == "false":
        return False
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value


def _parse_table_line(line: str, prefix: str) -> tuple[str, list[str], list[list[str]]]:
    match = re.fullmatch(rf"{prefix} ([^(=]+)\(([^)]*)\)=(.*)", line)
    if not match:
        raise ValueError(f"Invalid {prefix} table line: {line!r}")
    label = match.group(1)
    columns = [column.strip() for column in match.group(2).split(",") if column.strip()]
    rows = [_parse_tuple(row) for row in _split_tuples(match.group(3))]
    return label, columns, rows


def _split_tuples(value: str) -> list[str]:
    tuples = []
    depth = 0
    start = None
    for index, char in enumerate(value):
        if char == "(":
            if depth == 0:
                start = index + 1
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0 and start is not None:
                tuples.append(value[start:index])
                start = None
    if depth != 0:
        raise ValueError(f"Unbalanced tuple list: {value!r}")
    return tuples


def _parse_tuple(value: str) -> list[str]:
    reader = csv.reader(StringIO(value), skipinitialspace=False)
    return next(reader)


def _graph_signature(graph: Graph) -> dict[str, object]:
    graph.validate()
    nodes = {
        node_id: (node.type, tuple(sorted(node.props.items())))
        for node_id, node in sorted(graph.nodes.items())
    }
    edges = {
        edge.key: tuple(sorted(edge.props.items()))
        for edge in sorted(graph.edges.values(), key=lambda item: item.key)
    }
    return {"nodes": nodes, "edges": edges}

