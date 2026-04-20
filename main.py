"""
main.py — Hybrid Quantum-Classical Route Optimization System
============================================================
Usage:
    python main.py                                    # synthetic graph
    python main.py --cities "Coimbatore, Chennai, Salem"
    python main.py --cities "Delhi → Mumbai → Pune → Bangalore"
"""
import sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.graph_generator import generate_graph, build_city_graph, parse_cities, graph_summary
from utils.metrics import measure_time, calculate_distance, comparison_table, format_route, complexity_table
from utils.visualization import (draw_graph, draw_comparison, plot_quantum_counts,
                                  plot_distance_comparison, plot_qaoa_convergence, plot_annealing_energy)
from classical.tsp_bruteforce import tsp_bruteforce
from classical.dijkstra import dijkstra
from classical.genetic_algo import genetic_algorithm
from quantum.quantum_optimizer import run_qaoa, run_quantum_annealing, run_grover, quantum_circuit_stats


def sep(title=""):
    print("\n" + "="*62)
    if title: print(f"  {title}"); print("="*62)


def main():
    parser = argparse.ArgumentParser(description="Hybrid Quantum-Classical TSP Optimizer")
    parser.add_argument("--cities", type=str, default=None,
                        help='Cities e.g. "Coimbatore, Chennai, Salem"')
    parser.add_argument("--shots", type=int, default=1024)
    parser.add_argument("--qaoa-p", type=int, default=1)
    args = parser.parse_args()

    sep("Hybrid Quantum-Classical Route Optimization System")

    # ── Graph Setup ──────────────────────────────────────────────────
    if args.cities:
        city_names = parse_cities(args.cities)
        if len(city_names) < 3:
            print("  ❌ Minimum 3 cities required."); sys.exit(1)
        print(f"  Cities: {city_names}")
        print("  Fetching real-world distances (OpenStreetMap + OSRM)...")
        G, coords, method, errors = build_city_graph(city_names)
        if G is None:
            print("  ❌ Could not build graph. Check city names."); sys.exit(1)
        for e in errors: print(f"  ⚠️  {e}")
        print(f"  ✅ Distance source: {method}")
    else:
        print("  Mode: Synthetic graph (no --cities provided)")
        G = generate_graph(5, seed=42)
        method = "Synthetic"

    summary = graph_summary(G)
    labels  = {i: l for i, l in enumerate(summary["nodes"])}
    sep("Graph Summary")
    print(f"  Cities : {summary['nodes']}")
    print(f"  Source : {method}")
    print(f"  Matrix :")
    mat_labels = summary["nodes"]
    print(f"    {'':12}" + "".join(f"{c[:8]:>10}" for c in mat_labels))
    from utils.graph_generator import get_distance_matrix
    mat = get_distance_matrix(G)
    for i, row in enumerate(mat):
        print(f"    {mat_labels[i][:12]:12}" + "".join(f"{v:>10.1f}" for v in row))

    results = {}

    # ── Brute Force ──────────────────────────────────────────────────
    sep("1. Brute Force TSP  [O(n!)]")
    (bf_route, bf_dist), bf_t = measure_time(tsp_bruteforce, G)
    print(f"  Route    : {format_route(bf_route, G)}")
    print(f"  Distance : {bf_dist:.2f} km")
    print(f"  Time     : {bf_t}s")
    results["Brute Force"] = {"route": bf_route, "distance": round(bf_dist,2), "time": bf_t, "color": "#3498db"}

    # ── Dijkstra ─────────────────────────────────────────────────────
    sep("2. Dijkstra Shortest Path  [O(E log V)]")
    nodes = list(G.nodes)
    (dijk_path, dijk_dist), dijk_t = measure_time(dijkstra, G, nodes[0], nodes[-1])
    lbl = nx.get_node_attributes(G, "label")
    print(f"  Path     : {lbl.get(nodes[0], nodes[0])} → {lbl.get(nodes[-1], nodes[-1])}")
    print(f"  Distance : {dijk_dist:.2f} km")
    print(f"  Time     : {dijk_t}s")
    results["Dijkstra"] = {"route": dijk_path, "distance": round(dijk_dist,2), "time": dijk_t, "color": "#2ecc71"}

    # ── Genetic Algorithm ─────────────────────────────────────────────
    sep("3. Genetic Algorithm  [O(gen × pop)]")
    (ga_route, ga_dist), ga_t = measure_time(genetic_algorithm, G)
    print(f"  Route    : {format_route(ga_route, G)}")
    print(f"  Distance : {ga_dist:.2f} km")
    print(f"  Time     : {ga_t}s")
    results["Genetic Algo"] = {"route": ga_route, "distance": round(ga_dist,2), "time": ga_t, "color": "#e67e22"}

    # ── QAOA ─────────────────────────────────────────────────────────
    sep(f"4. QAOA (p={args.qaoa_p} layers)  [Hybrid Quantum-Classical]")
    print("  Running QAOA with COBYLA optimizer...")
    (qaoa_route, qaoa_dist, qaoa_info), qaoa_t = measure_time(run_qaoa, G, p=args.qaoa_p, shots=args.shots)
    print(f"  Route    : {format_route(qaoa_route, G)}")
    print(f"  Distance : {qaoa_dist:.2f} km")
    print(f"  γ params : {[f'{g:.3f}' for g in qaoa_info['gamma']]}")
    print(f"  β params : {[f'{b:.3f}' for b in qaoa_info['beta']]}")
    print(f"  Time     : {qaoa_t}s")
    results["QAOA"] = {"route": qaoa_route, "distance": round(qaoa_dist,2), "time": qaoa_t, "color": "#8e44ad"}

    # ── Quantum Annealing ─────────────────────────────────────────────
    sep("5. Quantum Annealing (QUBO)  [O(iter × n²)]")
    (qa_route, qa_dist, energy_curve), qa_t = measure_time(run_quantum_annealing, G)
    print(f"  Route    : {format_route(qa_route, G)}")
    print(f"  Distance : {qa_dist:.2f} km")
    print(f"  Final E  : {energy_curve[-1]:.2f}")
    print(f"  Time     : {qa_t}s")
    results["Quantum Anneal"] = {"route": qa_route, "distance": round(qa_dist,2), "time": qa_t, "color": "#e74c3c"}

    # ── Grover Search ─────────────────────────────────────────────────
    sep("6. Grover's Search  [O(√N)]")
    (grover_route, grover_dist, grover_info), grover_t = measure_time(run_grover, G, shots=args.shots)
    print(f"  Route    : {format_route(grover_route, G)}")
    print(f"  Distance : {grover_dist:.2f} km")
    print(f"  Speedup  : Classical {grover_info['classical_complexity']} → Quantum {grover_info['speedup']}")
    print(f"  Target ⟩ : |{grover_info['target_state']}⟩")
    results["Grover"] = {"route": grover_route, "distance": round(grover_dist,2), "time": grover_t, "color": "#1abc9c"}

    # ── Comparison ────────────────────────────────────────────────────
    sep("Performance Comparison")
    print(comparison_table(results, optimal_dist=bf_dist))
    sep("Complexity Summary")
    for algo, comp in complexity_table().items():
        print(f"  {algo:<22}: {comp}")

    # ── Visualizations ────────────────────────────────────────────────
    sep("Visualizations")
    draw_graph(G, route=bf_route, title=f"Brute Force Optimal | {bf_dist:.1f} km")
    draw_comparison(G, results)
    plot_distance_comparison(results)
    plot_quantum_counts(qaoa_info["counts"], title="QAOA Measurement Probabilities")
    plot_qaoa_convergence(qaoa_info["convergence"])
    plot_annealing_energy(energy_curve)
    plot_quantum_counts(grover_info["counts"], title="Grover's Algorithm — State Probabilities")

    sep("Complete")
    print("  Run 'streamlit run ui/app.py' for the interactive UI.\n")


if __name__ == "__main__":
    import networkx as nx
    main()