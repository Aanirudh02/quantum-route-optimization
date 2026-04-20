from itertools import permutations
from typing import List, Tuple
import networkx as nx
from utils.metrics import calculate_distance


def tsp_bruteforce(G: nx.Graph) -> Tuple[List[int], float]:
    """
    Exact TSP solution using brute-force (all permutations).
    Fixes node 0 as start to avoid counting rotations.
    
    ⚠️ High time complexity: O(n!)
    Suitable only for small graphs (n ≤ 10).
    
    Returns:
        best_route: list of node indices
        best_distance: total route distance
    """
    nodes = list(G.nodes)
    if len(nodes) == 0:
        return [], 0

    # Fix the first city and permute the rest
    start = nodes[0]
    rest = nodes[1:]

    best_route = None
    best_distance = float('inf')

    for perm in permutations(rest):
        route = [start] + list(perm)
        dist = calculate_distance(route, G)
        if dist < best_distance:
            best_distance = dist
            best_route = route

    return best_route, best_distance