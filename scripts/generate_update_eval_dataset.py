from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from graphproto import Edge, Graph, Node, Patch


FORMATS = {
    "graphwire_readable": lambda graph: graph.to_protocol(),
    "graphwire_compact_v4": lambda graph: graph.to_compact_protocol("v4"),
    "graphwire_compact_v4_meta": lambda graph: graph.to_compact_protocol("v4_meta"),
    "graphwire_schema_table": lambda graph: graph.to_compact_protocol("schema_table"),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out",
        default=str(ROOT / "data" / "eval" / "graphwire_update_eval.jsonl"),
        help="Output JSONL path.",
    )
    args = parser.parse_args()

    rows = []
    for case in update_cases():
        for graph_format, encode in FORMATS.items():
            old_graph = encode(case["old_graph"])
            expected_graph = encode(case["updated_graph"])
            request_text = build_request(graph_format, old_graph, case["instruction"])
            rows.append(
                {
                    "id": f"{case['id']}::{graph_format}",
                    "task_type": "graph_update",
                    "dataset": case["dataset"],
                    "graph_format": graph_format,
                    "old_graph": old_graph,
                    "instruction": case["instruction"],
                    "tags": case["tags"],
                    "request": request_text,
                    "expected_patch": case["patch"].to_protocol(),
                    "expected_graph": expected_graph,
                    "checks": case["checks"],
                    "rejects": case.get("rejects", []),
                    "stats": {
                        "chars": len(request_text),
                        "approx_tokens": max(1, round(len(request_text) / 4)),
                    },
                }
            )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Wrote {out_path} ({len(rows)} rows)")


def update_cases() -> list[dict[str, Any]]:
    cases = [
        task_add_review_case(),
        task_mark_done_case(),
        org_move_backend_case(),
        org_add_designer_case(),
        user_item_purchase_case(),
        user_item_segment_case(),
        movie_add_actor_case(),
        movie_update_genre_case(),
        code_add_cache_case(),
        code_remove_import_case(),
        citation_add_paper_case(),
        city_update_route_case(),
        task_batch_block_todo_case(),
        org_delete_sales_manager_case(),
        user_item_merge_items_case(),
        movie_replace_director_case(),
        code_rename_models_case(),
        citation_retopic_and_rewire_case(),
        city_delete_cascade_case(),
        task_insert_security_gate_case(),
        task_delete_api_rewire_case(),
        task_owner_reassign_case(),
        org_move_engineering_team_case(),
        org_split_frontend_case(),
        org_promote_account_exec_case(),
        user_item_remove_low_ratings_case(),
        user_item_add_bundle_case(),
        user_item_bulk_segment_case(),
        movie_split_actor_case(),
        movie_delete_movie_case(),
        movie_batch_scifi_case(),
        code_extract_repository_case(),
        code_delete_utils_case(),
        code_move_api_layer_case(),
        citation_merge_topics_case(),
        citation_delete_p1_rewire_case(),
        city_batch_reduce_distances_case(),
        city_rename_city_case(),
    ]
    return [materialize(case) for case in cases]


def materialize(case: dict[str, Any]) -> dict[str, Any]:
    updated = clone_graph(case["old_graph"])
    updated.apply_patch(case["patch"])
    return {**case, "updated_graph": updated}


def task_graph() -> Graph:
    return Graph(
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


def task_add_review_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_node(Node("review", "Task", {"status": "todo", "owner": "Gia"}))
    patch.add_edge(Edge("review", "depends_on", "tests"))
    patch.delete_edge("deploy", "depends_on", "tests")
    patch.add_edge(Edge("deploy", "depends_on", "review"))
    return {
        "id": "task_add_review_before_deploy",
        "dataset": "task_dag_toy",
        "old_graph": task_graph(),
        "instruction": "Add a new task review owned by Gia with status todo. review depends on tests. deploy should depend on review instead of depending directly on tests.",
        "patch": patch,
        "tags": ["add_node", "add_edge", "delete_edge", "rewire", "multi_step"],
        "checks": ["review", "Gia", "todo", "deploy", "tests"],
        "rejects": ["deploy,tests", "deploy|tests", "deploy>tests", "e deploy depends_on tests"],
    }


def task_mark_done_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("db", "Task", {"status": "done", "owner": "Cy"}))
    return {
        "id": "task_mark_db_done",
        "dataset": "task_dag_toy",
        "old_graph": task_graph(),
        "instruction": "Mark db as done. Keep its owner as Cy and keep all dependencies unchanged.",
        "patch": patch,
        "tags": ["update_node_property", "preserve_edges"],
        "checks": ["db", "done", "Cy"],
    }


def org_graph() -> Graph:
    return Graph(
        nodes=[
            Node("ceo", "Employee", {"role": "CEO", "team": "Exec"}),
            Node("eng_mgr", "Employee", {"role": "Manager", "team": "Engineering"}),
            Node("sales_mgr", "Employee", {"role": "Manager", "team": "Sales"}),
            Node("backend", "Employee", {"role": "Engineer", "team": "Engineering"}),
            Node("frontend", "Employee", {"role": "Engineer", "team": "Engineering"}),
            Node("account_exec", "Employee", {"role": "Seller", "team": "Sales"}),
        ],
        edges=[
            Edge("ceo", "manages", "eng_mgr"),
            Edge("ceo", "manages", "sales_mgr"),
            Edge("eng_mgr", "manages", "backend"),
            Edge("eng_mgr", "manages", "frontend"),
            Edge("sales_mgr", "manages", "account_exec"),
        ],
    )


def org_move_backend_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_edge("eng_mgr", "manages", "backend")
    patch.add_edge(Edge("ceo", "manages", "backend"))
    return {
        "id": "org_move_backend_to_ceo",
        "dataset": "org_tree_toy",
        "old_graph": org_graph(),
        "instruction": "Move backend so that ceo directly manages backend. eng_mgr should no longer directly manage backend.",
        "patch": patch,
        "tags": ["delete_edge", "add_edge", "rewire"],
        "checks": ["ceo", "backend"],
        "rejects": ["eng_mgr,backend", "eng_mgr|backend", "eng_mgr>backend", "e eng_mgr manages backend"],
    }


def org_add_designer_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_node(Node("designer", "Employee", {"role": "Designer", "team": "Product"}))
    patch.add_edge(Edge("eng_mgr", "manages", "designer"))
    return {
        "id": "org_add_designer",
        "dataset": "org_tree_toy",
        "old_graph": org_graph(),
        "instruction": "Add designer as an Employee with role Designer and team Product. eng_mgr directly manages designer.",
        "patch": patch,
        "tags": ["add_node", "add_edge"],
        "checks": ["designer", "Designer", "Product", "eng_mgr"],
    }


def user_item_graph() -> Graph:
    return Graph(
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
            Edge("u3", "bought", "i2", {"rating": 5}),
        ],
    )


def user_item_purchase_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_edge(Edge("u2", "bought", "i4", {"rating": 5}))
    return {
        "id": "user_item_add_purchase",
        "dataset": "user_item_bipartite_toy",
        "old_graph": user_item_graph(),
        "instruction": "Add a new purchase: u2 bought i4 with rating 5.",
        "patch": patch,
        "tags": ["add_edge", "edge_property"],
        "checks": ["u2", "i4", "5"],
    }


def user_item_segment_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("u2", "User", {"segment": "pro"}))
    return {
        "id": "user_item_upgrade_u2",
        "dataset": "user_item_bipartite_toy",
        "old_graph": user_item_graph(),
        "instruction": "Change u2 from segment free to segment pro. Keep all purchases unchanged.",
        "patch": patch,
        "tags": ["update_node_property", "preserve_edges"],
        "checks": ["u2", "pro"],
        "rejects": ["u2 User segment=free", "u2,free", "u2|free"],
    }


def movie_graph() -> Graph:
    return Graph(
        nodes=[
            Node("m1", "Movie", {"genre": "sci-fi", "year": 1999}),
            Node("m2", "Movie", {"genre": "drama", "year": 2001}),
            Node("a1", "Actor", {"name": "Ava"}),
            Node("a2", "Actor", {"name": "Ben"}),
            Node("d1", "Director", {"name": "Dia"}),
        ],
        edges=[
            Edge("a1", "acted_in", "m1"),
            Edge("a2", "acted_in", "m1"),
            Edge("d1", "directed", "m1"),
        ],
    )


def movie_add_actor_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_node(Node("a3", "Actor", {"name": "Cia"}))
    patch.add_edge(Edge("a3", "acted_in", "m2"))
    return {
        "id": "movie_add_actor_to_m2",
        "dataset": "movie_kg_toy",
        "old_graph": movie_graph(),
        "instruction": "Add actor a3 with name Cia, and add that a3 acted_in m2.",
        "patch": patch,
        "tags": ["add_node", "add_edge", "multi_type"],
        "checks": ["a3", "Cia", "m2"],
    }


def movie_update_genre_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("m2", "Movie", {"genre": "thriller", "year": 2001}))
    return {
        "id": "movie_update_m2_genre",
        "dataset": "movie_kg_toy",
        "old_graph": movie_graph(),
        "instruction": "Change movie m2 genre from drama to thriller. Keep year 2001.",
        "patch": patch,
        "tags": ["update_node_property"],
        "checks": ["m2", "thriller", "2001"],
        "rejects": ["m2 Movie genre=drama", "m2,drama", "m2|drama"],
    }


def code_graph() -> Graph:
    return Graph(
        nodes=[
            Node("api.py", "File", {"layer": "api"}),
            Node("service.py", "File", {"layer": "service"}),
            Node("db.py", "File", {"layer": "data"}),
            Node("models.py", "File", {"layer": "data"}),
            Node("utils.py", "File", {"layer": "common"}),
        ],
        edges=[
            Edge("api.py", "imports", "service.py"),
            Edge("service.py", "imports", "db.py"),
            Edge("service.py", "imports", "models.py"),
            Edge("db.py", "imports", "utils.py"),
        ],
    )


def code_add_cache_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_node(Node("cache.py", "File", {"layer": "data"}))
    patch.add_edge(Edge("service.py", "imports", "cache.py"))
    return {
        "id": "code_add_cache_dependency",
        "dataset": "code_dependency_toy",
        "old_graph": code_graph(),
        "instruction": "Add cache.py as a File with layer data. service.py imports cache.py.",
        "patch": patch,
        "tags": ["add_node", "add_edge", "code_graph"],
        "checks": ["cache.py", "data", "service.py"],
    }


def code_remove_import_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_edge("service.py", "imports", "db.py")
    return {
        "id": "code_remove_service_db_import",
        "dataset": "code_dependency_toy",
        "old_graph": code_graph(),
        "instruction": "Remove the direct import from service.py to db.py. Keep all files and other imports.",
        "patch": patch,
        "tags": ["delete_edge", "preserve_nodes", "code_graph"],
        "checks": ["service.py", "models.py", "utils.py"],
        "rejects": ["service.py,db.py", "service.py|db.py", "service.py>db.py", "e service.py imports db.py"],
    }


def citation_graph() -> Graph:
    return Graph(
        nodes=[
            Node("p1", "Paper", {"topic": "GNN", "year": 2017}),
            Node("p2", "Paper", {"topic": "GNN", "year": 2018}),
            Node("p3", "Paper", {"topic": "KG", "year": 2019}),
        ],
        edges=[
            Edge("p2", "cites", "p1"),
            Edge("p3", "cites", "p1"),
        ],
    )


def citation_add_paper_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_node(Node("p4", "Paper", {"topic": "KG", "year": 2020}))
    patch.add_edge(Edge("p4", "cites", "p3"))
    patch.add_edge(Edge("p4", "cites", "p1"))
    return {
        "id": "citation_add_p4",
        "dataset": "citation_toy_subset",
        "old_graph": citation_graph(),
        "instruction": "Add paper p4 with topic KG and year 2020. p4 cites p3 and p1.",
        "patch": patch,
        "tags": ["add_node", "add_edges", "directed"],
        "checks": ["p4", "KG", "2020", "p3", "p1"],
    }


def city_graph() -> Graph:
    return Graph(
        nodes=[
            Node("A", "City", {"region": "north"}),
            Node("B", "City", {"region": "north"}),
            Node("C", "City", {"region": "central"}),
            Node("D", "City", {"region": "south"}),
        ],
        edges=[
            Edge("A", "road", "B", {"distance": 5}),
            Edge("B", "road", "C", {"distance": 4}),
            Edge("C", "road", "D", {"distance": 7}),
            Edge("A", "road", "C", {"distance": 10}),
        ],
    )


def city_update_route_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_edge(Edge("A", "road", "C", {"distance": 8}))
    patch.add_node(Node("E", "City", {"region": "south"}))
    patch.add_edge(Edge("D", "road", "E", {"distance": 3}))
    return {
        "id": "city_update_route_and_add_e",
        "dataset": "city_route_weighted_toy",
        "old_graph": city_graph(),
        "instruction": "Change the A road C distance from 10 to 8. Add city E in region south and add road D to E with distance 3.",
        "patch": patch,
        "tags": ["update_edge_property", "add_node", "add_edge", "weighted"],
        "checks": ["A", "C", "8", "E", "south", "D", "3"],
        "rejects": ["A,C,10", "A|C|10", "A>C[", "distance=10"],
    }


def task_batch_block_todo_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("db", "Task", {"status": "blocked", "owner": "Cy"}))
    patch.update_node(Node("frontend", "Task", {"status": "blocked", "owner": "Dee"}))
    patch.update_node(Node("tests", "Task", {"status": "blocked", "owner": "Eli"}))
    return {
        "id": "task_batch_block_todo",
        "dataset": "task_dag_toy",
        "old_graph": task_graph(),
        "instruction": "For every Task whose status is todo, change status to blocked. Keep owners and all depends_on edges unchanged.",
        "patch": patch,
        "tags": ["batch_update", "conditional_update", "preserve_edges"],
        "checks": ["db", "blocked", "frontend", "tests", "Cy", "Dee", "Eli"],
        "rejects": ["db Task owner=Cy status=todo", "frontend Task owner=Dee status=todo", "tests Task owner=Eli status=todo"],
    }


def org_delete_sales_manager_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("sales_mgr")
    patch.add_edge(Edge("ceo", "manages", "account_exec"))
    return {
        "id": "org_delete_sales_mgr_reassign_reports",
        "dataset": "org_tree_toy",
        "old_graph": org_graph(),
        "instruction": "Remove sales_mgr from the graph. Any direct report of sales_mgr should become directly managed by ceo. Keep all other employees and reporting edges.",
        "patch": patch,
        "tags": ["delete_node", "cascade_delete_edges", "rewire", "preserve_others"],
        "checks": ["ceo", "account_exec"],
        "rejects": ["sales_mgr", "sales_mgr,account_exec", "sales_mgr|account_exec", "sales_mgr>account_exec"],
    }


def user_item_merge_items_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("i2")
    patch.add_edge(Edge("u3", "bought", "i1", {"rating": 5}))
    return {
        "id": "user_item_merge_i2_into_i1",
        "dataset": "user_item_bipartite_toy",
        "old_graph": user_item_graph(),
        "instruction": "Merge item i2 into item i1. Remove i2. Any purchase that pointed to i2 should point to i1 with the same rating. Keep other purchases unchanged.",
        "patch": patch,
        "tags": ["merge_node", "delete_node", "rewire_edges", "preserve_edge_property"],
        "checks": ["u3", "i1", "5"],
        "rejects": ["i2"],
    }


def movie_replace_director_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_node(Node("d2", "Director", {"name": "Eon"}))
    patch.delete_edge("d1", "directed", "m1")
    patch.add_edge(Edge("d2", "directed", "m1"))
    return {
        "id": "movie_replace_m1_director",
        "dataset": "movie_kg_toy",
        "old_graph": movie_graph(),
        "instruction": "Add director d2 with name Eon. Replace the director of m1: d2 directed m1, and d1 should no longer directly direct m1.",
        "patch": patch,
        "tags": ["add_node", "delete_edge", "add_edge", "replace_relation"],
        "checks": ["d2", "Eon", "m1"],
        "rejects": ["d1,m1", "d1|m1", "d1>m1", "e d1 directed m1"],
    }


def code_rename_models_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("models.py")
    patch.add_node(Node("entities.py", "File", {"layer": "data"}))
    patch.add_edge(Edge("service.py", "imports", "entities.py"))
    return {
        "id": "code_rename_models_to_entities",
        "dataset": "code_dependency_toy",
        "old_graph": code_graph(),
        "instruction": "Rename models.py to entities.py. All imports that pointed to models.py should point to entities.py. Keep layer data.",
        "patch": patch,
        "tags": ["rename_node", "delete_node", "add_node", "rewire_edges", "code_graph"],
        "checks": ["entities.py", "data", "service.py"],
        "rejects": ["models.py"],
    }


def citation_retopic_and_rewire_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("p3", "Paper", {"topic": "GNN", "year": 2019}))
    patch.delete_edge("p3", "cites", "p1")
    patch.add_edge(Edge("p3", "cites", "p2"))
    return {
        "id": "citation_retopic_p3_and_rewire",
        "dataset": "citation_toy_subset",
        "old_graph": citation_graph(),
        "instruction": "Change p3 topic to GNN. p3 should cite p2 instead of p1. Keep p3 year unchanged.",
        "patch": patch,
        "tags": ["update_node_property", "delete_edge", "add_edge", "rewire", "directed"],
        "checks": ["p3", "GNN", "2019", "p2"],
        "rejects": ["p3,p1", "p3|p1", "p3>p1", "e p3 cites p1"],
    }


def city_delete_cascade_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("C")
    patch.add_edge(Edge("B", "road", "D", {"distance": 11}))
    return {
        "id": "city_delete_c_add_b_d",
        "dataset": "city_route_weighted_toy",
        "old_graph": city_graph(),
        "instruction": "Remove city C and all roads incident to C. Then add a road from B to D with distance 11. Keep A, B, and D.",
        "patch": patch,
        "tags": ["delete_node", "cascade_delete_edges", "add_edge", "weighted"],
        "checks": ["A", "B", "D", "11"],
        "rejects": ["A,C", "B,C", "C,D", "A>C", "B>C", "C>D", "(A,C", "(B,C", "(C,D"],
    }


def task_insert_security_gate_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_node(Node("security", "Task", {"status": "todo", "owner": "Ivy"}))
    patch.delete_edge("deploy", "depends_on", "frontend")
    patch.delete_edge("deploy", "depends_on", "tests")
    patch.add_edge(Edge("security", "depends_on", "frontend"))
    patch.add_edge(Edge("security", "depends_on", "tests"))
    patch.add_edge(Edge("deploy", "depends_on", "security"))
    return {
        "id": "task_insert_security_gate",
        "dataset": "task_dag_toy",
        "old_graph": task_graph(),
        "instruction": "Insert a new security task owned by Ivy with status todo before deploy. security depends on frontend and tests. deploy should depend only on security, not directly on frontend or tests.",
        "patch": patch,
        "tags": ["add_node", "delete_edge", "add_edges", "rewire", "multi_step", "preserve_others"],
        "checks": ["security", "Ivy", "todo", "deploy", "frontend", "tests"],
        "rejects": ["deploy,frontend", "deploy,tests", "deploy|frontend", "deploy|tests", "deploy>frontend", "deploy>tests"],
    }


def task_delete_api_rewire_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("api")
    patch.add_edge(Edge("frontend", "depends_on", "design"))
    patch.add_edge(Edge("tests", "depends_on", "design"))
    return {
        "id": "task_delete_api_rewire_dependents",
        "dataset": "task_dag_toy",
        "old_graph": task_graph(),
        "instruction": "Remove task api. Any task that depended on api should now depend on design. Keep db, deploy, frontend, tests, and design.",
        "patch": patch,
        "tags": ["delete_node", "cascade_delete_edges", "rewire_edges", "preserve_others"],
        "checks": ["frontend", "design", "tests", "deploy", "db"],
        "rejects": ["api", "frontend,api", "tests,api", "frontend|api", "tests|api"],
    }


def task_owner_reassign_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("api", "Task", {"status": "done", "owner": "Ana"}))
    patch.update_node(Node("design", "Task", {"status": "done", "owner": "Bo"}))
    return {
        "id": "task_swap_api_design_owners",
        "dataset": "task_dag_toy",
        "old_graph": task_graph(),
        "instruction": "Swap owners between api and design. api should be owned by Ana, design should be owned by Bo. Keep both statuses done and keep all edges unchanged.",
        "patch": patch,
        "tags": ["batch_update", "update_node_property", "preserve_edges"],
        "checks": ["api", "Ana", "design", "Bo", "done"],
        "rejects": ["api,Bo", "design,Ana", "api|Bo", "design|Ana"],
    }


def org_move_engineering_team_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_edge("eng_mgr", "manages", "backend")
    patch.delete_edge("eng_mgr", "manages", "frontend")
    patch.add_edge(Edge("sales_mgr", "manages", "backend"))
    patch.add_edge(Edge("sales_mgr", "manages", "frontend"))
    patch.update_node(Node("backend", "Employee", {"role": "Engineer", "team": "Sales"}))
    patch.update_node(Node("frontend", "Employee", {"role": "Engineer", "team": "Sales"}))
    return {
        "id": "org_move_engineers_to_sales",
        "dataset": "org_tree_toy",
        "old_graph": org_graph(),
        "instruction": "Move backend and frontend from eng_mgr to sales_mgr. Also change their team to Sales. Keep their role Engineer.",
        "patch": patch,
        "tags": ["batch_update", "rewire_edges", "update_node_property", "preserve_others"],
        "checks": ["sales_mgr", "backend", "frontend", "Sales", "Engineer"],
        "rejects": ["eng_mgr,backend", "eng_mgr,frontend", "eng_mgr|backend", "eng_mgr|frontend"],
    }


def org_split_frontend_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("frontend")
    patch.add_node(Node("web", "Employee", {"role": "Engineer", "team": "Engineering"}))
    patch.add_node(Node("mobile", "Employee", {"role": "Engineer", "team": "Engineering"}))
    patch.add_edge(Edge("eng_mgr", "manages", "web"))
    patch.add_edge(Edge("eng_mgr", "manages", "mobile"))
    return {
        "id": "org_split_frontend",
        "dataset": "org_tree_toy",
        "old_graph": org_graph(),
        "instruction": "Split frontend into two employees: web and mobile. Both are Engineers on Engineering, both directly managed by eng_mgr. Remove frontend.",
        "patch": patch,
        "tags": ["delete_node", "add_node", "add_edges", "split_node", "cascade_delete_edges"],
        "checks": ["web", "mobile", "Engineer", "Engineering", "eng_mgr"],
        "rejects": ["frontend"],
    }


def org_promote_account_exec_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("account_exec", "Employee", {"role": "Manager", "team": "Sales"}))
    patch.add_node(Node("sales_ops", "Employee", {"role": "Ops", "team": "Sales"}))
    patch.add_edge(Edge("account_exec", "manages", "sales_ops"))
    return {
        "id": "org_promote_account_exec",
        "dataset": "org_tree_toy",
        "old_graph": org_graph(),
        "instruction": "Promote account_exec to role Manager. Add sales_ops as an Employee with role Ops and team Sales. account_exec directly manages sales_ops.",
        "patch": patch,
        "tags": ["update_node_property", "add_node", "add_edge", "multi_step"],
        "checks": ["account_exec", "Manager", "sales_ops", "Ops", "Sales"],
    }


def user_item_remove_low_ratings_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_edge("u2", "bought", "i1")
    return {
        "id": "user_item_remove_low_ratings",
        "dataset": "user_item_bipartite_toy",
        "old_graph": user_item_graph(),
        "instruction": "Remove every bought edge whose rating is below 4. Keep all users and items.",
        "patch": patch,
        "tags": ["conditional_delete", "delete_edge", "edge_property", "preserve_nodes"],
        "checks": ["u1", "i1", "u1", "i3", "u3", "i2"],
        "rejects": ["u2,i1", "u2|i1", "u2>i1"],
    }


def user_item_add_bundle_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_node(Node("bundle1", "Item", {"category": "bundle"}))
    patch.add_edge(Edge("u1", "bought", "bundle1", {"rating": 5}))
    patch.add_edge(Edge("u3", "bought", "bundle1", {"rating": 5}))
    return {
        "id": "user_item_add_bundle_for_pro",
        "dataset": "user_item_bipartite_toy",
        "old_graph": user_item_graph(),
        "instruction": "Add item bundle1 with category bundle. Every pro user buys bundle1 with rating 5. Free users do not buy bundle1.",
        "patch": patch,
        "tags": ["add_node", "conditional_add_edges", "edge_property", "multi_step"],
        "checks": ["bundle1", "bundle", "u1", "u3", "5"],
        "rejects": ["u2,bundle1", "u2|bundle1", "u2>bundle1"],
    }


def user_item_bulk_segment_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("u1", "User", {"segment": "vip"}))
    patch.update_node(Node("u3", "User", {"segment": "vip"}))
    return {
        "id": "user_item_bulk_pro_to_vip",
        "dataset": "user_item_bipartite_toy",
        "old_graph": user_item_graph(),
        "instruction": "Change every User with segment pro to segment vip. Keep free users unchanged and keep all bought edges.",
        "patch": patch,
        "tags": ["batch_update", "conditional_update", "update_node_property", "preserve_edges"],
        "checks": ["u1", "vip", "u3", "vip", "u2", "free"],
        "rejects": ["u1,pro", "u3,pro", "u1|pro", "u3|pro"],
    }


def movie_split_actor_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("a2")
    patch.add_node(Node("a2a", "Actor", {"name": "BenA"}))
    patch.add_node(Node("a2b", "Actor", {"name": "BenB"}))
    patch.add_edge(Edge("a2a", "acted_in", "m1"))
    patch.add_edge(Edge("a2b", "acted_in", "m1"))
    return {
        "id": "movie_split_actor_a2",
        "dataset": "movie_kg_toy",
        "old_graph": movie_graph(),
        "instruction": "Split actor a2 into a2a named BenA and a2b named BenB. Remove a2. Both new actors acted_in every movie that a2 acted_in.",
        "patch": patch,
        "tags": ["split_node", "delete_node", "add_node", "rewire_edges", "multi_type"],
        "checks": ["a2a", "BenA", "a2b", "BenB", "m1"],
        "rejects": ["a2 Actor", "a2,m1", "a2|m1", "a2>m1"],
    }


def movie_delete_movie_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("m1")
    return {
        "id": "movie_delete_m1_cascade",
        "dataset": "movie_kg_toy",
        "old_graph": movie_graph(),
        "instruction": "Delete movie m1 and all acted_in or directed edges connected to m1. Keep m2 and all people.",
        "patch": patch,
        "tags": ["delete_node", "cascade_delete_edges", "multi_type", "preserve_others"],
        "checks": ["m2", "a1", "a2", "d1"],
        "rejects": ["m1", "a1,m1", "a2,m1", "d1,m1", "a1|m1", "a2|m1", "d1|m1"],
    }


def movie_batch_scifi_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("m1", "Movie", {"genre": "classic-sci-fi", "year": 1999}))
    return {
        "id": "movie_batch_scifi_classic",
        "dataset": "movie_kg_toy",
        "old_graph": movie_graph(),
        "instruction": "For every Movie with genre sci-fi and year before 2000, change genre to classic-sci-fi. Keep all edges unchanged.",
        "patch": patch,
        "tags": ["conditional_update", "update_node_property", "preserve_edges"],
        "checks": ["m1", "classic-sci-fi", "1999"],
        "rejects": ["m1,sci-fi", "m1|sci-fi"],
    }


def code_extract_repository_case() -> dict[str, Any]:
    patch = Patch()
    patch.add_node(Node("repo.py", "File", {"layer": "data"}))
    patch.delete_edge("service.py", "imports", "db.py")
    patch.delete_edge("service.py", "imports", "models.py")
    patch.add_edge(Edge("service.py", "imports", "repo.py"))
    patch.add_edge(Edge("repo.py", "imports", "db.py"))
    patch.add_edge(Edge("repo.py", "imports", "models.py"))
    return {
        "id": "code_extract_repository",
        "dataset": "code_dependency_toy",
        "old_graph": code_graph(),
        "instruction": "Extract a new repo.py file in layer data. service.py should import repo.py instead of importing db.py or models.py directly. repo.py imports db.py and models.py.",
        "patch": patch,
        "tags": ["add_node", "delete_edge", "add_edges", "rewire", "code_graph", "multi_step"],
        "checks": ["repo.py", "data", "service.py", "db.py", "models.py"],
        "rejects": ["service.py,db.py", "service.py,models.py", "service.py|db.py", "service.py|models.py"],
    }


def code_delete_utils_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("utils.py")
    return {
        "id": "code_delete_utils",
        "dataset": "code_dependency_toy",
        "old_graph": code_graph(),
        "instruction": "Delete utils.py and all imports pointing to utils.py. Keep all other files and imports unchanged.",
        "patch": patch,
        "tags": ["delete_node", "cascade_delete_edges", "code_graph", "preserve_others"],
        "checks": ["api.py", "service.py", "db.py", "models.py"],
        "rejects": ["utils.py"],
    }


def code_move_api_layer_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("api.py", "File", {"layer": "gateway"}))
    return {
        "id": "code_move_api_layer",
        "dataset": "code_dependency_toy",
        "old_graph": code_graph(),
        "instruction": "Change api.py layer from api to gateway. Keep every import unchanged.",
        "patch": patch,
        "tags": ["update_node_property", "preserve_edges", "code_graph"],
        "checks": ["api.py", "gateway", "service.py"],
        "rejects": ["api.py File layer=api", "api.py,api", "api.py|api"],
    }


def citation_merge_topics_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_node(Node("p3", "Paper", {"topic": "Graph", "year": 2019}))
    return {
        "id": "citation_kg_to_graph",
        "dataset": "citation_toy_subset",
        "old_graph": citation_graph(),
        "instruction": "Change every Paper with topic KG to topic Graph. Keep years and citations unchanged.",
        "patch": patch,
        "tags": ["conditional_update", "update_node_property", "preserve_edges", "directed"],
        "checks": ["p3", "Graph", "2019"],
        "rejects": ["p3,KG", "p3|KG"],
    }


def citation_delete_p1_rewire_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("p1")
    patch.add_edge(Edge("p2", "cites", "p3"))
    return {
        "id": "citation_delete_p1_rewire_to_p3",
        "dataset": "citation_toy_subset",
        "old_graph": citation_graph(),
        "instruction": "Delete p1. Any paper that cited p1 should cite p3 instead, except p3 should not cite itself.",
        "patch": patch,
        "tags": ["delete_node", "cascade_delete_edges", "rewire_edges", "directed"],
        "checks": ["p2", "p3"],
        "rejects": ["p1", "p3,p3", "p3|p3"],
    }


def city_batch_reduce_distances_case() -> dict[str, Any]:
    patch = Patch()
    patch.update_edge(Edge("A", "road", "C", {"distance": 8}))
    patch.update_edge(Edge("C", "road", "D", {"distance": 5}))
    return {
        "id": "city_reduce_long_roads",
        "dataset": "city_route_weighted_toy",
        "old_graph": city_graph(),
        "instruction": "For every road with distance greater than 6, reduce distance by 2. Keep all city nodes and other roads unchanged.",
        "patch": patch,
        "tags": ["batch_update", "conditional_update", "update_edge_property", "weighted", "preserve_nodes"],
        "checks": ["A", "C", "8", "C", "D", "5"],
        "rejects": ["A,C,10", "C,D,7", "A|C|10", "C|D|7"],
    }


def city_rename_city_case() -> dict[str, Any]:
    patch = Patch()
    patch.delete_node("D")
    patch.add_node(Node("Delta", "City", {"region": "south"}))
    patch.add_edge(Edge("C", "road", "Delta", {"distance": 7}))
    return {
        "id": "city_rename_d_delta",
        "dataset": "city_route_weighted_toy",
        "old_graph": city_graph(),
        "instruction": "Rename city D to Delta. All roads that used D should use Delta with the same distance. Keep D's region south.",
        "patch": patch,
        "tags": ["rename_node", "delete_node", "add_node", "rewire_edges", "weighted"],
        "checks": ["Delta", "south", "C", "7"],
        "rejects": ["D City", "C,D", "C|D", "C>D"],
    }


def clone_graph(graph: Graph) -> Graph:
    return Graph(
        nodes=[Node(node.id, node.type, dict(node.props)) for node in graph.nodes.values()],
        edges=[Edge(edge.source, edge.relation, edge.target, dict(edge.props)) for edge in graph.edges.values()],
    )


def build_request(graph_format: str, old_graph: str, instruction: str) -> str:
    return "\n".join(
        [
            "Update the graph according to the instruction.",
            "Output the full updated graph, not a patch. Use the same GraphWire format as the input.",
            "For GraphWire: T/@ defines aliases; M is metadata; N/NODE defines nodes; E/EDGE defines edges; src,dst are edge endpoints.",
            f"Graph format: {graph_format}",
            "Old graph:",
            old_graph,
            f"Instruction: {instruction}",
            "Updated graph:",
        ]
    )


if __name__ == "__main__":
    main()
