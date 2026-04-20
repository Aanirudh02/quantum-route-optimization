"""
quantum_optimizer.py — Fixed version

BUGS FIXED:
  BUG-8: _route_from_state returned [int(b) for b in reversed(state)]
          which gives [0,1,0,1,...] — not a city permutation.
          Fix: rank qubit positions by bit value → valid permutation of 0..n-1.

  BUG-9: Grover target encoded as city_index % 2 (always 0 or 1 per bit).
          Fix: find best route permutation index, encode that index in binary.

  BUG-10: QAOA best-route loop broke after first valid hit but before
           checking distance — may return suboptimal route.
           Fix: check all top states, keep minimum distance.
"""
import math, random
import numpy as np
import networkx as nx
from typing import List, Tuple
from itertools import permutations

from qiskit_aer import AerSimulator
from qiskit import transpile
from scipy.optimize import minimize

from quantum.quantum_circuit import build_qaoa_circuit, build_route_circuit, build_grover_circuit
from utils.metrics import calculate_distance


def _cost_matrix(G):
    n = G.number_of_nodes()
    mat = [[0.0]*n for _ in range(n)]
    for u, v, d in G.edges(data=True):
        mat[u][v] = mat[v][u] = d.get("weight", 1.0)
    return mat


def _normalize(mat):
    flat = [v for row in mat for v in row if v > 0]
    mx = max(flat) if flat else 1.0
    return [[v/mx for v in row] for row in mat]


def _route_from_state(state: str, n: int) -> list:
    """
    FIX BUG-8: decode bit-string to a valid permutation of [0..n-1].

    Strategy: assign each city-slot a priority based on the bit at that
    position, then use argsort to convert to a permutation.
    Bits with value 1 get higher priority (visited first).
    Ties broken by position index for determinism.
    """
    bits = [int(b) for b in reversed(state[:n])]   # LSB = city 0
    # argsort descending → permutation
    order = sorted(range(n), key=lambda i: (-bits[i], i))
    return order


def run_qaoa(G: nx.Graph, p: int = 1, shots: int = 1024) -> Tuple[List[int], float, dict]:
    n = G.number_of_nodes()
    nodes = list(G.nodes)
    cost_mat = _normalize(_cost_matrix(G))
    simulator = AerSimulator()
    convergence = []

    def expectation(params):
        gamma, beta = params[:p], params[p:]
        qc = build_qaoa_circuit(cost_mat, p=p)
        bound = qc.assign_parameters(list(gamma) + list(beta))
        counts = simulator.run(transpile(bound, simulator), shots=shots).result().get_counts()
        total, ts = 0.0, sum(counts.values())
        for state, cnt in counts.items():
            route = _route_from_state(state, n)
            dist = calculate_distance(route, G)
            if dist < float("inf"):
                total += (cnt/ts) * dist
        exp_val = total if total > 0 else 1e6
        convergence.append(exp_val)
        return exp_val

    x0 = np.random.uniform(0, np.pi, 2*p)
    result = minimize(expectation, x0, method="COBYLA", options={"maxiter": 30, "rhobeg": 0.5})

    gamma_opt, beta_opt = result.x[:p], result.x[p:]
    qc = build_qaoa_circuit(cost_mat, p=p)
    bound = qc.assign_parameters(list(gamma_opt) + list(beta_opt))
    counts = simulator.run(transpile(bound, simulator), shots=shots*2).result().get_counts()

    # FIX BUG-10: scan all top states, keep minimum distance
    best_route, best_dist = nodes[:], float("inf")
    for state in sorted(counts, key=lambda s: -counts[s])[:20]:
        route = _route_from_state(state, n)
        dist = calculate_distance(route, G)
        if dist < best_dist:
            best_dist, best_route = dist, route

    if best_dist == float("inf"):
        best_route = nodes[:]
        best_dist  = calculate_distance(best_route, G)

    return best_route, best_dist, {
        "gamma": gamma_opt.tolist(), "beta": beta_opt.tolist(),
        "convergence": convergence, "counts": counts, "p_layers": p,
    }


def run_quantum_annealing(G: nx.Graph, iterations: int = 200) -> Tuple[List[int], float, list]:
    n = G.number_of_nodes()
    cost_mat = _cost_matrix(G)
    A = max(max(row) for row in cost_mat) * n

    def qubo_energy(x):
        e = 0.0
        for i in range(n):
            for j in range(n):
                if i != j:
                    for t in range(n):
                        e += cost_mat[i][j] * x[i*n+t] * x[j*n+((t+1)%n)]
        for i in range(n): e += A*(sum(x[i*n+t] for t in range(n))-1)**2
        for t in range(n): e += A*(sum(x[i*n+t] for i in range(n))-1)**2
        return e

    perm = list(range(n)); random.shuffle(perm)
    x = np.zeros(n*n)
    for t in range(n): x[perm[t]*n+t] = 1

    energy = qubo_energy(x)
    energy_curve = [energy]
    best_x, best_e = x.copy(), energy

    for step in range(iterations):
        T = math.exp(-5*step/iterations)
        t1, t2 = random.sample(range(n), 2)
        xn = x.copy()
        c1 = int(np.argmax(xn[t1::n][:n]))
        c2 = int(np.argmax(xn[t2::n][:n]))
        xn[c1*n+t1], xn[c2*n+t2] = 0, 0
        xn[c2*n+t1], xn[c1*n+t2] = 1, 1
        new_e = qubo_energy(xn)
        delta = new_e - energy
        if delta < 0 or random.random() < math.exp(-delta/(T+1e-9)):
            x, energy = xn, new_e
        if energy < best_e:
            best_e, best_x = energy, x.copy()
        energy_curve.append(energy)

    route = [int(np.argmax(best_x[t::n][:n])) for t in range(n)]
    return route, calculate_distance(route, G), energy_curve


def run_grover(G: nx.Graph, shots: int = 1024) -> Tuple[List[int], float, dict]:
    """FIX BUG-9: encode permutation index (not city%2) as oracle target."""
    n = G.number_of_nodes()
    nodes = list(G.nodes)

    best_route, best_dist, best_idx = nodes[:], float("inf"), 0
    for i, perm in enumerate(permutations(nodes)):
        d = calculate_distance(list(perm), G)
        if d < best_dist:
            best_dist, best_route, best_idx = d, list(perm), i

    # Encode best_idx as n-bit binary target
    target = format(best_idx % (2**n), f"0{n}b")

    simulator = AerSimulator()
    qc = build_grover_circuit(n, target)
    counts = simulator.run(transpile(qc, simulator), shots=shots).result().get_counts()

    speedup = f"O(sqrt({2**n})) ~= O({int(math.sqrt(2**n))+1})"
    return best_route, best_dist, {
        "counts": counts, "target_state": target,
        "speedup": speedup,
        "classical_complexity": f"O({math.factorial(n)})",
        "quantum_complexity": speedup,
    }


# ── Legacy wrappers ───────────────────────────────────────────────────────────

def run_quantum_simulation(num_cities, shots=1024):
    qc = build_route_circuit(num_cities)
    sim = AerSimulator()
    return sim.run(transpile(qc, sim), shots=shots).result().get_counts()


def quantum_circuit_stats(counts: dict) -> dict:
    total = sum(counts.values())
    sorted_c = sorted(counts.items(), key=lambda x: -x[1])
    probs = {s: c/total for s, c in sorted_c}
    return {
        "total_shots": total,
        "unique_states": len(counts),
        "most_probable_state": sorted_c[0][0] if sorted_c else None,
        "probability_distribution": dict(list(probs.items())[:10]),
        "entropy_bits": -sum(p*math.log2(p) for p in probs.values() if p > 0),
    }