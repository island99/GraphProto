import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from graphproto import from_edge_list


# A tiny 6-node slice of Zachary's Karate Club graph.
# Edge weights come from the commonly distributed NetworkX dataset.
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

graph = from_edge_list(edges, relation="knows", node_type="Person")

if __name__ == "__main__":
    print(graph.to_protocol())
