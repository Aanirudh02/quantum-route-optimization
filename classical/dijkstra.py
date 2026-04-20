import heapq
from typing import List, Dict, Optional, Tuple
import networkx as nx


def dijkstra(G: nx.Graph, source: int, destination: int) -> Tuple[List[int], float]:
    """
    Dijkstra's shortest path algorithm between source and destination.
    
    Concept:
        - Greedy algorithm: always expands the lowest-cost known node
        - Guaranteed optimal for non-negative weights
    
    Args:
        G: weighted undirected graph
        source: starting node
        destination: target node
    
    Returns:
        path: list of nodes from source to destination
        distance: total path distance
    """
    # Priority queue: (cumulative_cost, node)
    heap = [(0, source)]
    dist = {node: float('inf') for node in G.nodes}
    dist[source] = 0
    prev: Dict[int, Optional[int]] = {node: None for node in G.nodes}
    visited = set()

    while heap:
        current_dist, u = heapq.heappop(heap)

        if u in visited:
            continue
        visited.add(u)

        if u == destination:
            break

        for v in G.neighbors(u):
            weight = G[u][v].get('weight', 1)
            new_dist = current_dist + weight

            if new_dist < dist[v]:
                dist[v] = new_dist
                prev[v] = u
                heapq.heappush(heap, (new_dist, v))

    # Reconstruct path
    path = []
    node = destination
    while node is not None:
        path.append(node)
        node = prev[node]
    path.reverse()

    # Validate path
    if not path or path[0] != source:
        return [], float('inf')

    return path, dist[destination]


def dijkstra_all_pairs(G: nx.Graph) -> Dict[Tuple[int, int], Tuple[List[int], float]]:
    """
    Compute Dijkstra shortest paths between all node pairs.
    Returns dict keyed by (source, dest) -> (path, distance).
    """
    results = {}
    nodes = list(G.nodes)
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            s, d = nodes[i], nodes[j]
            path, dist = dijkstra(G, s, d)
            results[(s, d)] = (path, dist)
            results[(d, s)] = (list(reversed(path)), dist)
    return results