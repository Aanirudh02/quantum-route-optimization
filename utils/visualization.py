"""
visualization.py — Fixed version

BUGS FIXED:
  BUG-5: Edges drawn AFTER nodes, hiding node labels.
          Fix: draw edges first, route-edges second, nodes+labels last.
  BUG-6: Node labels cut off for long city names.
          Fix: _short_label() truncates; node_size=900 + white border.
  BUG-7: Route edge colour hides node circle.
          Fix: nodes always drawn last (highest z-order).
"""
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import math


def _short_label(label: str, max_len: int = 9) -> str:
    return label if len(label) <= max_len else label[:max_len-1] + "."


def draw_graph(G, route=None, title="Route Graph", ax=None, show=True):
    pos = nx.get_node_attributes(G, "pos") or nx.spring_layout(G, seed=42)
    labels_full = nx.get_node_attributes(G, "label")
    labels = {n: _short_label(labels_full.get(n, str(n))) for n in G.nodes}

    created = ax is None
    if created:
        fig, ax = plt.subplots(figsize=(8, 6))

    ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
    ax.set_facecolor("#f0f4f8")

    # 1. All background edges (drawn first — lowest z-order)
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#bbbbbb", width=1.0, alpha=0.55)

    # 2. Route edges (still below nodes)
    if route and len(route) > 1:
        re = [(route[i], route[(i+1)%len(route)]) for i in range(len(route))]
        nx.draw_networkx_edges(G, pos, edgelist=re, ax=ax,
                               edge_color="#c0392b", width=3.5, alpha=0.9,
                               arrows=True, arrowstyle="-|>", arrowsize=18)

    # 3. Edge weight labels (only for route or small graphs)
    ew = nx.get_edge_attributes(G, "weight")
    show_ew = {}
    if route and len(route) > 1:
        for i in range(len(route)):
            u, v = route[i], route[(i+1)%len(route)]
            w = ew.get((u,v), ew.get((v,u)))
            if w: show_ew[(u,v)] = w
    elif G.number_of_edges() <= 12:
        show_ew = ew
    if show_ew:
        nx.draw_networkx_edge_labels(G, pos, edge_labels=show_ew, ax=ax,
                                     font_size=7, font_color="#222",
                                     bbox=dict(fc="white", ec="none", alpha=0.8, pad=1.5))

    # 4. Nodes (drawn AFTER edges — highest z-order)
    colors = ["#16a085" if (route and n == route[0])
              else "#27ae60" if (route and n in route)
              else "#2471a3" for n in G.nodes]
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=colors,
                           node_size=900, linewidths=1.8, edgecolors="white")

    # 5. Labels (on top of nodes)
    nx.draw_networkx_labels(G, pos, labels=labels, ax=ax,
                            font_color="white", font_weight="bold", font_size=8)

    ax.legend(handles=[
        mpatches.Patch(color="#2471a3", label="City"),
        mpatches.Patch(color="#27ae60", label="On Route"),
        mpatches.Patch(color="#16a085", label="Start"),
        mpatches.Patch(color="#c0392b", label="Route Edge"),
    ], fontsize=7, loc="best", framealpha=0.85)
    ax.axis("off")
    if show and created:
        plt.tight_layout(); plt.show()


def plot_distance_comparison(results: dict):
    algos = [k for k,v in results.items() if v.get("distance") not in (None, float("inf"))]
    dists  = [results[k]["distance"] for k in algos]
    colors = [results[k].get("color","#3498db") for k in algos]
    fig, ax = plt.subplots(figsize=(9, 4))
    bars = ax.bar(algos, dists, color=colors, edgecolor="black", alpha=0.85)
    ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
    ax.set_ylabel("Total Distance (km)"); ax.set_title("Algorithm Distance Comparison")
    plt.tight_layout(); plt.show()


def plot_quantum_counts(counts: dict, title="Quantum State Probabilities"):
    top = sorted(counts.items(), key=lambda x: -x[1])[:12]
    if not top: return
    states, vals = zip(*top)
    total = sum(counts.values())
    fig, ax = plt.subplots(figsize=(10, 4))
    bars = ax.bar([f"|{s}>" for s in states], [v/total for v in vals],
                  color="#8e44ad", edgecolor="black", alpha=0.85)
    ax.bar_label(bars, fmt="%.3f", padding=2, fontsize=7)
    ax.set_xlabel("Quantum State"); ax.set_ylabel("Probability"); ax.set_title(title)
    plt.xticks(rotation=45, ha="right"); plt.tight_layout(); plt.show()


def plot_qaoa_convergence(convergence: list):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(convergence, color="#e74c3c", linewidth=2, marker="o", markersize=4)
    ax.set_xlabel("COBYLA Iteration"); ax.set_ylabel("Expected Cost <H>")
    ax.set_title("QAOA Convergence"); ax.grid(True, alpha=0.3)
    plt.tight_layout(); plt.show()


def plot_annealing_energy(energy_curve: list):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(energy_curve, color="#f39c12", linewidth=1.5)
    ax.fill_between(range(len(energy_curve)), energy_curve, alpha=0.2, color="#f39c12")
    ax.set_xlabel("Iteration"); ax.set_ylabel("QUBO Energy")
    ax.set_title("Quantum Annealing — Energy Curve"); ax.grid(True, alpha=0.3)
    plt.tight_layout(); plt.show()


def draw_comparison(G, results: dict):
    n = len(results); cols = min(2, n); rows = math.ceil(n/cols)
    fig, axes = plt.subplots(rows, cols, figsize=(7*cols, 5*rows))
    if n == 1: axes = [axes]
    elif rows == 1: axes = list(axes)
    else: axes = [ax for row in axes for ax in row]
    for i, (algo, data) in enumerate(results.items()):
        draw_graph(G, route=data.get("route"), ax=axes[i], show=False,
                   title=f"{algo} | {data.get('distance','N/A')} km")
    for j in range(i+1, len(axes)): axes[j].set_visible(False)
    plt.suptitle("Algorithm Comparison", fontsize=14, fontweight="bold")
    plt.tight_layout(); plt.show()