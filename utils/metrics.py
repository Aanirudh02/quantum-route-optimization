"""
metrics.py — Distance, timing, accuracy, variance for performance analysis
"""
import time, math
import networkx as nx
from typing import List, Callable, Any, Tuple


def calculate_distance(route: List[int], G: nx.Graph) -> float:
    total = 0
    n = len(route)
    for i in range(n):
        u, v = route[i], route[(i+1) % n]
        total += G[u][v]["weight"] if G.has_edge(u, v) else float("inf")
    return total


def measure_time(func: Callable, *args, **kwargs) -> Tuple[Any, float]:
    t0 = time.perf_counter()
    result = func(*args, **kwargs)
    return result, round(time.perf_counter() - t0, 6)


def format_route(route: List[int], G: nx.Graph = None) -> str:
    labels = nx.get_node_attributes(G, "label") if G else {}
    names = [labels.get(n, str(n)) for n in route]
    return " → ".join(names) + (f" → {names[0]}" if names else "")


def accuracy_vs_optimal(distance: float, optimal: float) -> str:
    if optimal <= 0 or distance == float("inf"): return "N/A"
    gap = ((distance - optimal) / optimal) * 100
    return f"+{gap:.1f}%" if gap > 0 else "Optimal"


def complexity_table() -> dict:
    return {
        "Brute Force":         "O(n!)",
        "Genetic Algorithm":   "O(gen × pop)",
        "Dijkstra":            "O(E log V)",
        "QAOA":                "O(p × iters)",
        "Quantum Annealing":   "O(iter × n²)",
        "Grover Search":       "O(√N)"
    }


def comparison_table(results: dict, optimal_dist: float = None) -> str:
    header = f"{'Algorithm':<20} {'Distance':<14} {'Time (s)':<14} {'Accuracy':<12} Route"
    rows = [header, "-"*80]
    for algo, data in results.items():
        d = data.get("distance", "N/A")
        t = data.get("time", "N/A")
        acc = accuracy_vs_optimal(d, optimal_dist) if optimal_dist else "—"
        route = data.get("route", [])
        rstr = " → ".join(str(n) for n in route[:5]) + ("..." if len(route) > 5 else "")
        rows.append(f"{algo:<20} {str(d):<14} {str(t):<14} {acc:<12} {rstr}")
    return "\n".join(rows)