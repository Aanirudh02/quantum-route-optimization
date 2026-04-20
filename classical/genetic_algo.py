import random
from typing import List, Tuple
import networkx as nx
from utils.metrics import calculate_distance


# ─── Core GA Components ──────────────────────────────────────────────────────

def create_population(nodes: List[int], size: int) -> List[List[int]]:
    """Generate an initial population of random routes."""
    population = []
    for _ in range(size):
        route = nodes[:]
        random.shuffle(route)
        population.append(route)
    return population


def fitness(route: List[int], G: nx.Graph) -> float:
    """
    Fitness = 1 / distance (shorter route = higher fitness).
    Avoids division by zero for invalid routes.
    """
    dist = calculate_distance(route, G)
    return 1 / dist if dist > 0 else 0


def selection(population: List[List[int]], G: nx.Graph, k: int = 3) -> List[int]:
    """
    Tournament selection: pick k random individuals, return the fittest.
    """
    tournament = random.sample(population, k)
    return max(tournament, key=lambda r: fitness(r, G))


def ordered_crossover(parent1: List[int], parent2: List[int]) -> List[int]:
    """
    Ordered Crossover (OX1):
    - Copy a random sub-sequence from parent1
    - Fill remaining positions from parent2 in order
    """
    n = len(parent1)
    start, end = sorted(random.sample(range(n), 2))
    child = [None] * n
    child[start:end + 1] = parent1[start:end + 1]

    remaining = [gene for gene in parent2 if gene not in child]
    idx = 0
    for i in range(n):
        if child[i] is None:
            child[i] = remaining[idx]
            idx += 1
    return child


def mutate(route: List[int], mutation_rate: float = 0.1) -> List[int]:
    """
    Swap mutation: randomly swap two cities in the route.
    """
    route = route[:]
    for i in range(len(route)):
        if random.random() < mutation_rate:
            j = random.randint(0, len(route) - 1)
            route[i], route[j] = route[j], route[i]
    return route


# ─── Main GA Function ─────────────────────────────────────────────────────────

def genetic_algorithm(
    G: nx.Graph,
    population_size: int = 50,
    generations: int = 200,
    mutation_rate: float = 0.1,
    elite_size: int = 5
) -> Tuple[List[int], float]:
    """
    Genetic Algorithm for TSP approximation.
    
    Steps per generation:
        1. Select parents via tournament selection
        2. Create offspring via ordered crossover
        3. Apply swap mutation
        4. Preserve elite individuals (elitism)
    
    Returns:
        best_route: best found route
        best_distance: corresponding distance
    """
    nodes = list(G.nodes)
    population = create_population(nodes, population_size)

    best_route = None
    best_distance = float('inf')

    for gen in range(generations):
        # Evaluate and sort by fitness (descending)
        population.sort(key=lambda r: fitness(r, G), reverse=True)

        # Track global best
        current_best = population[0]
        current_dist = calculate_distance(current_best, G)
        if current_dist < best_distance:
            best_distance = current_dist
            best_route = current_best[:]

        # Elitism: keep top individuals
        new_population = population[:elite_size]

        # Fill the rest with crossover + mutation
        while len(new_population) < population_size:
            p1 = selection(population, G)
            p2 = selection(population, G)
            child = ordered_crossover(p1, p2)
            child = mutate(child, mutation_rate)
            new_population.append(child)

        population = new_population

    return best_route, best_distance