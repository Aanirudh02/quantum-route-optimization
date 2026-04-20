from itertools import permutations
from typing import List, Dict, Tuple
import networkx as nx
import math


def route_to_binary(route: List[int], num_cities: int) -> str:
    """
    Encode a route as a binary string for quantum representation.
    
    Strategy:
        Each city index is represented in binary.
        For n cities we need ceil(log2(n)) bits per city.
        
    Example (4 cities):
        Route [0,2,3,1] → "00" + "10" + "11" + "01" = "00101101"
    
    Args:
        route: list of city indices
        num_cities: total number of cities
    
    Returns:
        binary string
    """
    bits_per_city = max(1, math.ceil(math.log2(num_cities + 1)))
    return ''.join(format(city, f'0{bits_per_city}b') for city in route)


def binary_to_route(binary: str, num_cities: int) -> List[int]:
    """Decode a binary string back to a route."""
    bits_per_city = max(1, math.ceil(math.log2(num_cities + 1)))
    route = []
    for i in range(0, len(binary), bits_per_city):
        chunk = binary[i:i + bits_per_city]
        if len(chunk) == bits_per_city:
            route.append(int(chunk, 2))
    return route


def encode_cost_as_probability(
    G: nx.Graph,
    num_cities: int
) -> Dict[str, float]:
    """
    Map route costs to quantum probability amplitudes.
    
    Concept:
        Lower cost routes get higher probability (amplitude² ∝ 1/cost).
        This simulates how QAOA/quantum annealing would bias measurement
        results toward lower-energy (shorter) routes.
    
    Returns:
        dict mapping binary state → target probability
    """
    nodes = list(G.nodes)[:num_cities]
    cost_map: Dict[str, float] = {}

    for perm in permutations(nodes):
        route = list(perm)
        dist = sum(
            G[route[i]][route[(i + 1) % len(route)]].get('weight', 0)
            for i in range(len(route))
            if G.has_edge(route[i], route[(i + 1) % len(route)])
        )
        if dist == 0:
            continue
        binary = route_to_binary(route, num_cities)
        cost_map[binary] = 1.0 / dist  # Higher probability for lower cost

    # Normalize to sum = 1
    total = sum(cost_map.values())
    if total > 0:
        cost_map = {k: v / total for k, v in cost_map.items()}

    return cost_map


def get_best_route_from_encoding(
    cost_probs: Dict[str, float],
    num_cities: int
) -> Tuple[List[int], float]:
    """
    Identify the best route from the cost-probability mapping.
    
    Returns:
        route: decoded route list
        probability: its assigned probability
    """
    if not cost_probs:
        return [], 0.0

    best_binary = max(cost_probs, key=cost_probs.get)
    best_prob = cost_probs[best_binary]
    best_route = binary_to_route(best_binary, num_cities)
    return best_route, best_prob


def encode_route_to_angles(route: List[int], num_cities: int) -> List[float]:
    """
    Map a route to rotation angles for parameterized quantum gates (Ry).
    
    Concept (QAOA-inspired):
        Route positions are mapped to angles θ_i = π * (city_index / max_index).
        Ry(θ) rotates the qubit in the Y-axis, biasing toward |0⟩ or |1⟩.
    
    Returns:
        list of rotation angles (radians) for each qubit
    """
    max_city = max(num_cities - 1, 1)
    angles = [math.pi * (city / max_city) for city in route]
    return angles