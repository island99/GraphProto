from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from graphproto import Edge, Graph, Node, from_edge_list


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out",
        default=str(ROOT / "data" / "eval" / "graphwire_eval.jsonl"),
        help="Output JSONL path.",
    )
    args = parser.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    rows = []
    for spec in dataset_specs():
        variants = graph_variants(spec["graph"])
        for graph_format, graph_text in variants.items():
            for item in spec["questions"]:
                request = build_request(graph_format, graph_text, item["question"])
                rows.append(
                    {
                        "id": f"{spec['id']}::{graph_format}::{item['qid']}",
                        "dataset": spec["id"],
                        "source": spec["source"],
                        "graph_format": graph_format,
                        "graph": graph_text,
                        "question": item["question"],
                        "request": request,
                        "answer": item["answer"],
                        "checks": item["checks"],
                        "rejects": item.get("rejects", []),
                        "stats": {
                            "chars": len(request),
                            "approx_tokens": max(1, round(len(request) / 4)),
                        },
                    }
                )

    with out_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Wrote {out_path} ({len(rows)} rows)")


def dataset_specs() -> list[dict[str, Any]]:
    return [
        karate_spec(),
        florentine_spec(),
        citation_spec(),
        org_tree_spec(),
        task_dag_spec(),
        user_item_bipartite_spec(),
        city_route_spec(),
        movie_kg_spec(),
        code_dependency_spec(),
    ]


def karate_spec() -> dict[str, Any]:
    edges = [
        ("0", "1", {"weight": 4}),
        ("0", "2", {"weight": 5}),
        ("0", "3", {"weight": 3}),
        ("0", "4", {"weight": 3}),
        ("0", "5", {"weight": 3}),
        ("1", "2", {"weight": 6}),
        ("1", "3", {"weight": 3}),
        ("2", "3", {"weight": 3}),
    ]
    return {
        "id": "karate_subset",
        "graph": from_edge_list(edges, relation="knows", node_type="Person"),
        "source": {
            "name": "Zachary's Karate Club graph",
            "note": "A 6-node weighted subset using the edge weights distributed by NetworkX.",
            "url": "https://networkx.org/documentation/stable/reference/generated/networkx.generators.social.karate_club_graph.html",
        },
        "questions": [
            q("count_nodes_edges", "How many nodes and edges are in the graph?", "6 nodes and 8 edges", ["6", "8"]),
            q(
                "neighbors_1",
                "Treating knows as an undirected relation, which nodes are directly connected to node 1?",
                "0, 2, and 3",
                ["0", "2", "3"],
            ),
            q("degree_0", "Treating knows as undirected, what is the degree of node 0?", "5", ["5"]),
            q(
                "max_weight",
                "Which edge has the largest weight, and what is that weight?",
                "1 knows 2, weight 6",
                ["1", "2", "6"],
            ),
            q(
                "common_neighbors",
                "Treating knows as undirected, which nodes are common neighbors of node 0 and node 1?",
                "2 and 3",
                ["2", "3"],
            ),
            q("incident_weight_0", "What is the sum of weights on edges incident to node 0?", "18", ["18"]),
            q(
                "two_hop_5_to_1",
                "Treating knows as undirected, is node 5 connected to node 1 within two hops? If yes, give one path.",
                "Yes: 5 -> 0 -> 1",
                ["yes", "5", "0", "1"],
            ),
            q(
                "path_4_to_3",
                "Treating knows as undirected, give a shortest path from node 4 to node 3.",
                "4 -> 0 -> 3",
                ["4", "0", "3"],
                rejects=["1", "2", "5"],
            ),
        ],
    }


def florentine_spec() -> dict[str, Any]:
    edges = [
        ("Acciaiuoli", "Medici"),
        ("Albizzi", "Ginori"),
        ("Albizzi", "Guadagni"),
        ("Bischeri", "Guadagni"),
        ("Ginori", "Ridolfi"),
        ("Guadagni", "Tornabuoni"),
        ("Medici", "Ridolfi"),
        ("Medici", "Tornabuoni"),
        ("Ridolfi", "Strozzi"),
        ("Strozzi", "Tornabuoni"),
    ]
    return {
        "id": "florentine_families_subset",
        "graph": from_edge_list(edges, relation="married", node_type="Family"),
        "source": {
            "name": "Florentine families marriage network",
            "note": "A small subset of the classic Padgett Florentine families network.",
            "url": "https://networkx.org/documentation/stable/reference/generated/networkx.generators.social.florentine_families_graph.html",
        },
        "questions": [
            q("count_nodes_edges", "How many families and marriage edges are in the graph?", "9 families and 10 edges", ["9", "10"]),
            q(
                "neighbors_medici",
                "Treating married as undirected, which families are directly connected to Medici?",
                "Acciaiuoli, Ridolfi, and Tornabuoni",
                ["Acciaiuoli", "Ridolfi", "Tornabuoni"],
                rejects=["Ginori", "Guadagni", "Strozzi", "Albizzi", "Bischeri"],
            ),
            q("degree_guadagni", "Treating married as undirected, what is the degree of Guadagni?", "3", ["3"]),
            q(
                "common_medici_strozzi",
                "Treating married as undirected, which families are common neighbors of Medici and Strozzi?",
                "Ridolfi and Tornabuoni",
                ["Ridolfi", "Tornabuoni"],
                rejects=["Acciaiuoli", "Ginori", "Guadagni", "Albizzi", "Bischeri"],
            ),
            q(
                "shortest_acciaiuoli_strozzi",
                "Treating married as undirected, give one shortest path from Acciaiuoli to Strozzi.",
                "Acciaiuoli -> Medici -> Ridolfi -> Strozzi",
                ["Acciaiuoli", "Medici", "Strozzi"],
            ),
            q(
                "degree_three_families",
                "Treating married as undirected, which families have degree 3?",
                "Guadagni, Medici, Ridolfi, and Tornabuoni",
                ["Guadagni", "Medici", "Ridolfi", "Tornabuoni"],
                rejects=["Acciaiuoli", "Albizzi", "Bischeri", "Ginori", "Strozzi"],
            ),
        ],
    }


def citation_spec() -> dict[str, Any]:
    graph = Graph(
        nodes=[
            Node("p1", "Paper", {"topic": "GNN", "year": 2017}),
            Node("p2", "Paper", {"topic": "GNN", "year": 2018}),
            Node("p3", "Paper", {"topic": "GNN", "year": 2019}),
            Node("p4", "Paper", {"topic": "KG", "year": 2019}),
            Node("p5", "Paper", {"topic": "KG", "year": 2020}),
        ],
        edges=[
            Edge("p2", "cites", "p1"),
            Edge("p3", "cites", "p1"),
            Edge("p3", "cites", "p2"),
            Edge("p4", "cites", "p1"),
            Edge("p5", "cites", "p3"),
            Edge("p5", "cites", "p4"),
        ],
    )
    return {
        "id": "citation_toy_subset",
        "graph": graph,
        "source": {
            "name": "Citation graph toy subset inspired by Cora-style citation networks",
            "note": "A tiny directed attribution-preserving graph for testing node properties and edge direction.",
            "url": "https://linqs.org/datasets/",
        },
        "questions": [
            q("count_nodes_edges", "How many Paper nodes and cites edges are in the graph?", "5 Paper nodes and 6 cites edges", ["5", "6"]),
            q("papers_citing_p1", "Which papers directly cite p1?", "p2, p3, and p4", ["p2", "p3", "p4"]),
            q("p3_outgoing", "How many papers does p3 cite directly?", "2", ["2"]),
            q("year_2020", "Which paper has year 2020?", "p5", ["p5"]),
            q("kg_topic", "Which papers have topic KG?", "p4 and p5", ["p4", "p5"]),
            q(
                "directed_path_p5_p1",
                "Following cites direction, is there a path from p5 to p1? Give one path if yes.",
                "Yes: p5 -> p3 -> p1",
                ["yes", "p5", "p1"],
            ),
        ],
    }


def org_tree_spec() -> dict[str, Any]:
    graph = Graph(
        nodes=[
            Node("ceo", "Employee", {"role": "CEO", "team": "Exec"}),
            Node("eng_mgr", "Employee", {"role": "Manager", "team": "Engineering"}),
            Node("sales_mgr", "Employee", {"role": "Manager", "team": "Sales"}),
            Node("backend", "Employee", {"role": "Engineer", "team": "Engineering"}),
            Node("frontend", "Employee", {"role": "Engineer", "team": "Engineering"}),
            Node("account_exec", "Employee", {"role": "Seller", "team": "Sales"}),
            Node("sales_ops", "Employee", {"role": "Ops", "team": "Sales"}),
        ],
        edges=[
            Edge("ceo", "manages", "eng_mgr"),
            Edge("ceo", "manages", "sales_mgr"),
            Edge("eng_mgr", "manages", "backend"),
            Edge("eng_mgr", "manages", "frontend"),
            Edge("sales_mgr", "manages", "account_exec"),
            Edge("sales_mgr", "manages", "sales_ops"),
        ],
    )
    return {
        "id": "org_tree_toy",
        "graph": graph,
        "source": {
            "name": "Toy organization tree",
            "note": "Synthetic rooted tree for hierarchy, ancestor, and attribute-filter questions.",
            "url": "",
        },
        "questions": [
            q("count", "How many Employee nodes and manages edges are in the graph?", "7 Employee nodes and 6 manages edges", ["7", "6"]),
            q("direct_reports_ceo", "Which employees are directly managed by ceo?", "eng_mgr and sales_mgr", ["eng_mgr", "sales_mgr"]),
            q("manager_backend", "Who directly manages backend?", "eng_mgr", ["eng_mgr"], rejects=["ceo", "sales_mgr"]),
            q("engineering_team", "Which employees have team Engineering?", "eng_mgr, backend, and frontend", ["eng_mgr", "backend", "frontend"]),
            q("leaves", "Which employees manage nobody?", "backend, frontend, account_exec, and sales_ops", ["backend", "frontend", "account_exec", "sales_ops"]),
            q("path_ceo_frontend", "Following manages direction, give the path from ceo to frontend.", "ceo -> eng_mgr -> frontend", ["ceo", "eng_mgr", "frontend"], rejects=["sales_mgr"]),
            q("same_manager_backend_frontend", "Do backend and frontend have the same direct manager? If yes, who?", "Yes, eng_mgr", ["yes", "eng_mgr"]),
        ],
    }


def task_dag_spec() -> dict[str, Any]:
    graph = Graph(
        nodes=[
            Node("design", "Task", {"status": "done", "owner": "Ana"}),
            Node("api", "Task", {"status": "done", "owner": "Bo"}),
            Node("db", "Task", {"status": "todo", "owner": "Cy"}),
            Node("frontend", "Task", {"status": "todo", "owner": "Dee"}),
            Node("tests", "Task", {"status": "todo", "owner": "Eli"}),
            Node("deploy", "Task", {"status": "blocked", "owner": "Fox"}),
        ],
        edges=[
            Edge("api", "depends_on", "design"),
            Edge("db", "depends_on", "design"),
            Edge("frontend", "depends_on", "api"),
            Edge("tests", "depends_on", "api"),
            Edge("tests", "depends_on", "db"),
            Edge("deploy", "depends_on", "frontend"),
            Edge("deploy", "depends_on", "tests"),
        ],
    )
    return {
        "id": "task_dag_toy",
        "graph": graph,
        "source": {
            "name": "Toy task dependency DAG",
            "note": "Synthetic DAG for dependency, blocker, status, and reachability questions.",
            "url": "",
        },
        "questions": [
            q("count", "How many Task nodes and depends_on edges are in the graph?", "6 Task nodes and 7 depends_on edges", ["6", "7"]),
            q("deploy_direct_dependencies", "Which tasks does deploy directly depend on?", "frontend and tests", ["frontend", "tests"]),
            q("api_dependents", "Which tasks directly depend on api?", "frontend and tests", ["frontend", "tests"]),
            q("todo_tasks", "Which tasks have status todo?", "db, frontend, and tests", ["db", "frontend", "tests"]),
            q("blocked_owner", "Who owns the blocked task?", "Fox", ["Fox"]),
            q("path_deploy_design", "Following depends_on direction, is there a path from deploy to design?", "Yes", ["yes"]),
            q("root_tasks", "Which task has no dependencies?", "design", ["design"], rejects=["api", "db"]),
        ],
    }


def user_item_bipartite_spec() -> dict[str, Any]:
    graph = Graph(
        nodes=[
            Node("u1", "User", {"segment": "pro"}),
            Node("u2", "User", {"segment": "free"}),
            Node("u3", "User", {"segment": "pro"}),
            Node("i1", "Item", {"category": "book"}),
            Node("i2", "Item", {"category": "book"}),
            Node("i3", "Item", {"category": "course"}),
            Node("i4", "Item", {"category": "tool"}),
        ],
        edges=[
            Edge("u1", "bought", "i1", {"rating": 5}),
            Edge("u1", "bought", "i3", {"rating": 4}),
            Edge("u2", "bought", "i1", {"rating": 3}),
            Edge("u2", "bought", "i2", {"rating": 4}),
            Edge("u3", "bought", "i2", {"rating": 5}),
            Edge("u3", "bought", "i3", {"rating": 5}),
            Edge("u3", "bought", "i4", {"rating": 2}),
        ],
    )
    return {
        "id": "user_item_bipartite_toy",
        "graph": graph,
        "source": {
            "name": "Toy user-item purchase graph",
            "note": "Synthetic bipartite graph for recommendation-style questions.",
            "url": "",
        },
        "questions": [
            q("count", "How many User nodes, Item nodes, and bought edges are in the graph?", "3 User nodes, 4 Item nodes, and 7 bought edges", ["3", "4", "7"]),
            q("u3_items", "Which items did u3 buy?", "i2, i3, and i4", ["i2", "i3", "i4"]),
            q("buyers_i1", "Which users bought i1?", "u1 and u2", ["u1", "u2"]),
            q("book_items", "Which items have category book?", "i1 and i2", ["i1", "i2"]),
            q("rating_5_edges", "Which bought edges have rating 5?", "u1 bought i1, u3 bought i2, and u3 bought i3", ["u1", "i1", "u3", "i2", "i3"]),
            q("pro_users", "Which users are in segment pro?", "u1 and u3", ["u1", "u3"]),
            q("u1_u3_common_items", "Which items were bought by both u1 and u3?", "i3", ["i3"], rejects=["i1", "i2", "i4"]),
        ],
    }


def city_route_spec() -> dict[str, Any]:
    graph = Graph(
        nodes=[
            Node("A", "City", {"region": "north"}),
            Node("B", "City", {"region": "north"}),
            Node("C", "City", {"region": "central"}),
            Node("D", "City", {"region": "south"}),
            Node("E", "City", {"region": "south"}),
        ],
        edges=[
            Edge("A", "road", "B", {"distance": 5}),
            Edge("B", "road", "C", {"distance": 4}),
            Edge("C", "road", "D", {"distance": 7}),
            Edge("A", "road", "C", {"distance": 10}),
            Edge("B", "road", "D", {"distance": 12}),
            Edge("D", "road", "E", {"distance": 3}),
            Edge("C", "road", "E", {"distance": 9}),
        ],
    )
    return {
        "id": "city_route_weighted_toy",
        "graph": graph,
        "source": {
            "name": "Toy weighted city route graph",
            "note": "Synthetic weighted graph for shortest route and edge-attribute questions.",
            "url": "",
        },
        "questions": [
            q("count", "How many City nodes and road edges are in the graph?", "5 City nodes and 7 road edges", ["5", "7"]),
            q("neighbors_c", "Treating road as undirected, which cities are directly connected to C?", "B, D, A, and E", ["A", "B", "D", "E"]),
            q("shortest_a_e", "Treating road as undirected and using distance, what is the shortest distance from A to E?", "14", ["14"]),
            q("shortest_path_a_e", "Give one shortest-distance path from A to E.", "A -> B -> C -> E", ["A", "B", "C", "E"], rejects=["D"]),
            q("max_distance", "Which road has the largest distance, and what is that distance?", "B road D, distance 12", ["B", "D", "12"]),
            q("south_cities", "Which cities have region south?", "D and E", ["D", "E"]),
            q("incident_b_sum", "What is the sum of distances on roads incident to B?", "21", ["21"]),
        ],
    }


def movie_kg_spec() -> dict[str, Any]:
    graph = Graph(
        nodes=[
            Node("m1", "Movie", {"genre": "sci-fi", "year": 1999}),
            Node("m2", "Movie", {"genre": "drama", "year": 2001}),
            Node("m3", "Movie", {"genre": "sci-fi", "year": 2010}),
            Node("a1", "Actor", {"name": "Ava"}),
            Node("a2", "Actor", {"name": "Ben"}),
            Node("a3", "Actor", {"name": "Cia"}),
            Node("d1", "Director", {"name": "Dia"}),
            Node("d2", "Director", {"name": "Eon"}),
        ],
        edges=[
            Edge("a1", "acted_in", "m1"),
            Edge("a2", "acted_in", "m1"),
            Edge("a2", "acted_in", "m2"),
            Edge("a3", "acted_in", "m3"),
            Edge("d1", "directed", "m1"),
            Edge("d1", "directed", "m3"),
            Edge("d2", "directed", "m2"),
        ],
    )
    return {
        "id": "movie_kg_toy",
        "graph": graph,
        "source": {
            "name": "Toy movie knowledge graph",
            "note": "Synthetic heterogeneous graph for multi-type and multi-relation questions.",
            "url": "",
        },
        "questions": [
            q("count_types", "How many Movie, Actor, and Director nodes are in the graph?", "3 Movie, 3 Actor, and 2 Director nodes", ["3", "2"]),
            q("actors_m1", "Which actors acted_in m1?", "a1 and a2", ["a1", "a2"]),
            q("director_m3", "Which director directed m3?", "d1", ["d1"], rejects=["d2"]),
            q("scifi_movies", "Which movies have genre sci-fi?", "m1 and m3", ["m1", "m3"]),
            q("a2_movies", "Which movies did a2 act in?", "m1 and m2", ["m1", "m2"]),
            q("d1_movies", "Which movies did d1 direct?", "m1 and m3", ["m1", "m3"]),
            q("movie_2001", "Which movie has year 2001?", "m2", ["m2"]),
        ],
    }


def code_dependency_spec() -> dict[str, Any]:
    graph = Graph(
        nodes=[
            Node("api.py", "File", {"layer": "api"}),
            Node("service.py", "File", {"layer": "service"}),
            Node("db.py", "File", {"layer": "data"}),
            Node("auth.py", "File", {"layer": "service"}),
            Node("models.py", "File", {"layer": "data"}),
            Node("utils.py", "File", {"layer": "common"}),
        ],
        edges=[
            Edge("api.py", "imports", "service.py"),
            Edge("api.py", "imports", "auth.py"),
            Edge("service.py", "imports", "db.py"),
            Edge("service.py", "imports", "models.py"),
            Edge("auth.py", "imports", "models.py"),
            Edge("db.py", "imports", "utils.py"),
            Edge("models.py", "imports", "utils.py"),
        ],
    )
    return {
        "id": "code_dependency_toy",
        "graph": graph,
        "source": {
            "name": "Toy Python import dependency graph",
            "note": "Synthetic directed graph for code-context and dependency reasoning questions.",
            "url": "",
        },
        "questions": [
            q("count", "How many File nodes and imports edges are in the graph?", "6 File nodes and 7 imports edges", ["6", "7"]),
            q("api_imports", "Which files does api.py directly import?", "service.py and auth.py", ["service.py", "auth.py"]),
            q("importers_models", "Which files directly import models.py?", "service.py and auth.py", ["service.py", "auth.py"]),
            q("data_layer", "Which files have layer data?", "db.py and models.py", ["db.py", "models.py"]),
            q("path_api_utils", "Following imports direction, is there a path from api.py to utils.py?", "Yes", ["yes"]),
            q("common_layer", "Which file has layer common?", "utils.py", ["utils.py"]),
            q("service_import_count", "How many files does service.py directly import?", "2", ["2"]),
        ],
    }


def graph_variants(graph: Graph) -> dict[str, str]:
    return {
        "graphwire_readable": graph.to_protocol(),
        "graphwire_compact_v1": graph.to_compact_protocol("v1"),
        "graphwire_compact_v2": graph.to_compact_protocol("v2"),
        "graphwire_compact_v3": graph.to_compact_protocol("v3"),
        "graphwire_compact_v4": graph.to_compact_protocol("v4"),
        "graphwire_compact_v4_meta": graph.to_compact_protocol("v4_meta"),
        "graphwire_compact_v5": graph.to_compact_protocol("v5"),
        "graphwire_schema_table": graph.to_compact_protocol("schema_table"),
        "json_graph": json.dumps(graph_to_json(graph), ensure_ascii=True, separators=(",", ":")),
    }


def graph_to_json(graph: Graph) -> dict[str, Any]:
    return {
        "nodes": [
            {"id": node.id, "type": node.type, **node.props}
            for node in sorted(graph.nodes.values(), key=lambda item: item.id)
        ],
        "edges": [
            {"source": edge.source, "relation": edge.relation, "target": edge.target, **edge.props}
            for edge in sorted(graph.edges.values(), key=lambda item: item.key)
        ],
    }


def q(qid: str, question: str, answer: str, checks: list[str], *, rejects: list[str] | None = None) -> dict[str, Any]:
    return {"qid": qid, "question": question, "answer": answer, "checks": checks, "rejects": rejects or []}


def build_request(graph_format: str, graph_text: str, question: str) -> str:
    return "\n".join(
        [
            "Answer the question using only the graph below.",
            "For GraphWire: T/@ defines aliases; M is metadata; N/NODE defines nodes; E/EDGE defines edges; src,dst are edge endpoints; '>' is a directed edge. If a question says undirected, treat each edge as bidirectional.",
            f"Graph format: {graph_format}",
            "Graph:",
            graph_text,
            f"Question: {question}",
            "Answer concisely.",
        ]
    )


if __name__ == "__main__":
    main()
