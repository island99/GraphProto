from graphproto import (
    Edge,
    Graph,
    Node,
    Patch,
    from_edge_list,
    from_json_graph,
    from_node_link,
    from_triples,
    graphs_equal,
    parse_readable,
    parse_schema_table,
)


def test_graph_to_protocol_is_compact_and_stable():
    graph = Graph(
        nodes=[Node("p1", "Paper", {"title": "Graph IR"}), Node("u1", "Person", {"name": "Ada"})],
        edges=[Edge("u1", "wrote", "p1", {"year": 2026})],
    )

    assert graph.to_protocol() == "\n".join(
        [
            "n p1 Paper title=\"Graph IR\"",
            "n u1 Person name=Ada",
            "e u1 wrote p1 year=2026",
        ]
    )


def test_graph_to_compact_protocol():
    graph = Graph(
        nodes=[Node("p1", "Paper"), Node("u1", "Person")],
        edges=[Edge("u1", "wrote", "p1", {"year": 2026})],
    )

    assert graph.to_compact_protocol("v1") == "\n".join(
        [
            "T A=Paper B=Person C=wrote D=year",
            "N A:p1",
            "N B:u1",
            "E C:u1>p1[D=2026]",
        ]
    )

    assert graph.to_compact_protocol("v4") == "\n".join(
        [
            "T A=Paper B=Person C=wrote D=year",
            "N A=p1",
            "N B=u1",
            "E C(src,dst,D)=(u1,p1,2026)",
        ]
    )

    assert graph.to_compact_protocol("v5") == "\n".join(
        [
            "T A=Paper B=Person C=wrote",
            "N A:p1",
            "N B:u1",
            "E C:u1>p1[year=2026]",
        ]
    )

    assert graph.to_compact_protocol("v4_meta") == "\n".join(
        [
            "M nodes=2 edges=1 directed=true node_types=Paper,Person relations=wrote",
            "H T=aliases; N=node table; E=edge table; src,dst=edge endpoints",
            "T A=Paper B=Person C=wrote D=year",
            "N A=p1",
            "N B=u1",
            "E C(src,dst,D)=(u1,p1,2026)",
        ]
    )

    assert graph.to_compact_protocol("schema_table") == "\n".join(
        [
            "M nodes=2 edges=1 directed=true",
            "NODE Paper(id)=(p1)",
            "NODE Person(id)=(u1)",
            "EDGE wrote(src,dst,year)=(u1,p1,2026)",
        ]
    )

    assert graph.to_compact_protocol() == graph.to_compact_protocol("v4_meta")

def test_patch_to_protocol():
    patch = Patch()
    patch.add_node(Node("c1", "Concept", {"name": "token saving"}))
    patch.add_edge(Edge("p1", "mentions", "c1"))
    patch.delete_edge("u1", "wrote", "p1")

    assert patch.to_protocol() == "\n".join(
        [
            "+ n c1 Concept name=\"token saving\"",
            "+ e p1 mentions c1",
            "- e u1 wrote p1",
        ]
    )


def test_apply_patch_updates_graph():
    graph = Graph(nodes=[Node("a"), Node("b")], edges=[Edge("a", "knows", "b")])
    patch = Patch()
    patch.update_node(Node("a", "Person", {"name": "Ada"}))
    patch.delete_edge("a", "knows", "b")
    patch.add_node(Node("c", "Project"))
    patch.add_edge(Edge("a", "works_on", "c"))

    graph.apply_patch(patch)

    assert graph.to_protocol() == "\n".join(
        [
            "n a Person name=Ada",
            "n b Thing",
            "n c Project",
            "e a works_on c",
        ]
    )


def test_from_triples():
    graph = from_triples([("Ada", "wrote", "GraphIR"), ("GraphIR", "year", 2026)])

    assert "n Ada Thing" in graph.to_protocol()
    assert "e Ada wrote GraphIR" in graph.to_protocol()
    assert "e GraphIR year lit:" in graph.to_protocol()


def test_from_edge_list():
    graph = from_edge_list([("0", "1", {"weight": 4}), ("0", "2", {"weight": 5})])

    assert graph.to_protocol() == "\n".join(
        [
            "n 0 Node",
            "n 1 Node",
            "n 2 Node",
            "e 0 connected_to 1 weight=4",
            "e 0 connected_to 2 weight=5",
        ]
    )


def test_from_json_graph():
    graph = from_json_graph(
        {
            "nodes": [{"id": "a", "type": "Person", "name": "Ada"}, {"id": "b", "label": "Paper"}],
            "edges": [{"from": "a", "to": "b", "type": "wrote", "year": 2026}],
        }
    )

    assert graph.to_protocol() == "\n".join(
        [
            "n a Person name=Ada",
            "n b Paper",
            "e a wrote b year=2026",
        ]
    )


def test_from_node_link():
    graph = from_node_link(
        {
            "nodes": [{"id": "a", "type": "Person"}, {"id": "b", "type": "Paper"}],
            "links": [{"source": "a", "target": "b", "relation": "wrote"}],
        }
    )

    assert graph.to_protocol() == "\n".join(
        [
            "n a Person",
            "n b Paper",
            "e a wrote b",
        ]
    )


def test_parse_readable_round_trip():
    graph = Graph(
        nodes=[Node("a", "Person", {"name": "Ada"}), Node("b", "Paper", {"year": 2026})],
        edges=[Edge("a", "wrote", "b")],
    )

    assert graphs_equal(parse_readable(graph.to_protocol()), graph)


def test_parse_schema_table_round_trip():
    graph = Graph(
        nodes=[Node("a", "Person", {"name": "Ada"}), Node("b", "Paper", {"year": 2026})],
        edges=[Edge("a", "wrote", "b")],
    )

    assert graphs_equal(parse_schema_table(graph.to_compact_protocol("schema_table")), graph)
