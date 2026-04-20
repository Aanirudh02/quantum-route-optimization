"""
app.py — Fixed Streamlit UI

FIXES APPLIED:
  - country_hint passed to build_city_graph so geocoding finds correct cities
  - Manual distance matrix UI shown when OSRM/Haversine may be inaccurate
  - Graph draw order fixed (nodes always on top of route edges)
  - Route results validated before display
"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

import streamlit as st
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd

from utils.graph_generator import generate_graph, build_city_graph, parse_cities, get_distance_matrix
from utils.metrics import calculate_distance, format_route, accuracy_vs_optimal, complexity_table
from utils.visualization import draw_graph, plot_qaoa_convergence, plot_annealing_energy, plot_quantum_counts

from classical.tsp_bruteforce import tsp_bruteforce
from classical.dijkstra import dijkstra
from classical.genetic_algo import genetic_algorithm
from quantum.quantum_optimizer import run_qaoa, run_quantum_annealing, run_grover, quantum_circuit_stats
from quantum.quantum_circuit import build_route_circuit, circuit_info

st.set_page_config(page_title="Quantum Route Optimizer", page_icon="⚛️", layout="wide")

st.title("⚛️ Hybrid Quantum-Classical Route Optimization")
st.caption("QAOA · Quantum Annealing · Grover Search · Brute Force · Genetic Algorithm · Dijkstra")
st.info("🗺️ Uses **OpenStreetMap + OSRM** road distances · Haversine fallback · Manual entry if needed")
st.divider()

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Configuration")
    input_mode = st.radio("Input Mode", ["Real Cities (Map)", "Synthetic (Demo)"])

    if input_mode == "Real Cities (Map)":
        n_cities = st.number_input("Number of Cities", 3, 6, 4)
        country_hint = st.text_input("Country/Region hint (helps geocoding)", value="India")
        city_fields = [st.text_input(f"City {i+1}", key=f"c{i}") for i in range(n_cities)]
        st.caption("Tip: use district/state names for small cities (e.g. 'Salem, Tamil Nadu')")
    else:
        n_cities = st.slider("Number of Cities", 3, 8, 4)
        seed = st.number_input("Random Seed", value=42)

    st.divider()
    st.markdown("**Algorithms**")
    use_bf  = st.checkbox("🔵 Brute Force",        True)
    use_dij = st.checkbox("🟢 Dijkstra",            True)
    use_ga  = st.checkbox("🟠 Genetic Algorithm",   True)
    use_qaoa= st.checkbox("🟣 QAOA",                True)
    use_qa  = st.checkbox("🔴 Quantum Annealing",   True)
    use_grv = st.checkbox("🟡 Grover Search",       True)

    with st.expander("Advanced"):
        shots  = st.select_slider("Quantum Shots", [256,512,1024,2048], 1024)
        qaoa_p = st.slider("QAOA p-layers", 1, 3, 1)
        ga_pop = st.slider("GA Population", 20, 100, 50)
        ga_gen = st.slider("GA Generations", 50, 300, 150)

    build_btn = st.button("🗺️ Build Graph", use_container_width=True, type="primary")
    run_btn   = st.button("🚀 Run Optimization", use_container_width=True)

# ── Session State ─────────────────────────────────────────────────────────────
for k in ["G","results","qaoa_info","energy_curve","grover_info","map_method","map_errors","manual_mode"]:
    if k not in st.session_state: st.session_state[k] = None

# ── Build Graph ───────────────────────────────────────────────────────────────
if build_btn:
    with st.spinner("Building graph..."):
        if input_mode == "Real Cities (Map)":
            names = [c.strip() for c in city_fields if c.strip()]
            if len(names) < 3:
                st.error("⚠️ Enter at least 3 city names."); st.stop()
            G, coords, method, errors = build_city_graph(names, country_hint=country_hint)
            if G is None:
                st.error("❌ Could not geocode cities. Check names or try Synthetic mode."); st.stop()
            st.session_state.map_method = method
            st.session_state.map_errors = errors
        else:
            G = generate_graph(n_cities, seed=int(seed))
            st.session_state.map_method = "Synthetic"
            st.session_state.map_errors = []

    st.session_state.G = G
    st.session_state.results = None
    st.success(f"✅ Graph built ({G.number_of_nodes()} cities) — Distance source: **{st.session_state.map_method}**")
    for e in (st.session_state.map_errors or []):
        st.warning(e)

G = st.session_state.G

# ── Manual Distance Override ──────────────────────────────────────────────────
if G is not None and input_mode == "Real Cities (Map)":
    with st.expander("✏️ Override distances manually (if API distances look wrong)"):
        st.caption("Enter road distances in km between each pair. Leave 0 to keep auto-computed value.")
        n = G.number_of_nodes()
        labels = nx.get_node_attributes(G, "label")
        city_labels = [labels.get(i, f"C{i}") for i in range(n)]
        mat = get_distance_matrix(G)
        edited = {}
        cols = st.columns(n)
        for i in range(n):
            for j in range(i+1, n):
                key = f"dist_{i}_{j}"
                val = st.number_input(
                    f"{city_labels[i]} ↔ {city_labels[j]} (km)",
                    min_value=0.0, value=float(mat[i][j]), step=1.0, key=key
                )
                edited[(i,j)] = val
        if st.button("Apply manual distances"):
            for (i,j), v in edited.items():
                if v > 0:
                    G[i][j]["weight"] = v
                    G[j][i]["weight"] = v if not G.is_directed() else G[j][i].get("weight", v)
            st.session_state.G = G
            st.success("✅ Manual distances applied.")

G = st.session_state.G

# ── Graph Preview ─────────────────────────────────────────────────────────────
if G is not None:
    labels = nx.get_node_attributes(G, "label")
    col1, col2 = st.columns([1.6, 1])
    with col1:
        st.subheader("📍 City Network")
        fig, ax = plt.subplots(figsize=(6, 4))
        draw_graph(G, ax=ax, show=False)
        st.pyplot(fig); plt.close(fig)
    with col2:
        st.subheader("📏 Distance Matrix (km)")
        mat = get_distance_matrix(G)
        city_labels = [labels.get(i, f"C{i}") for i in range(G.number_of_nodes())]
        df = pd.DataFrame(mat, index=city_labels, columns=city_labels).round(1)
        st.dataframe(df, use_container_width=True)
        st.subheader("⚛️ Circuit Info")
        info = circuit_info(build_route_circuit(G.number_of_nodes()))
        st.text(f"Qubits: {info['num_qubits']}  Depth: {info['depth']}")
        st.text(f"Gates: {info['gate_counts']}")
        with st.expander("Circuit Diagram"): st.code(info["circuit_diagram"])

# ── Run Optimization ──────────────────────────────────────────────────────────
if run_btn and G is not None:
    results, prog = {}, st.progress(0, "Starting...")
    steps = [use_bf, use_dij, use_ga, use_qaoa, use_qa, use_grv].count(True)
    done = [0]

    def tick(msg):
        done[0] += 1; prog.progress(done[0]/steps, msg)

    if use_bf:
        with st.spinner("Brute Force..."):
            t0 = time.perf_counter()
            r, d = tsp_bruteforce(G)
            results["Brute Force"] = {"route":r,"distance":round(d,2),"time":round(time.perf_counter()-t0,4),"color":"#3498db"}
        tick("Brute Force ✓")

    if use_dij:
        nodes = list(G.nodes)
        with st.spinner("Dijkstra..."):
            t0 = time.perf_counter()
            r, d = dijkstra(G, nodes[0], nodes[-1])
            results["Dijkstra"] = {"route":r,"distance":round(d,2),"time":round(time.perf_counter()-t0,4),"color":"#2ecc71"}
        tick("Dijkstra ✓")

    if use_ga:
        with st.spinner("Genetic Algorithm..."):
            t0 = time.perf_counter()
            r, d = genetic_algorithm(G, population_size=ga_pop, generations=ga_gen)
            results["Genetic Algo"] = {"route":r,"distance":round(d,2),"time":round(time.perf_counter()-t0,4),"color":"#e67e22"}
        tick("Genetic Algo ✓")

    if use_qaoa:
        with st.spinner(f"QAOA (p={qaoa_p}, COBYLA)..."):
            t0 = time.perf_counter()
            r, d, qaoa_info = run_qaoa(G, p=qaoa_p, shots=shots)
            st.session_state.qaoa_info = qaoa_info
            results["QAOA"] = {"route":r,"distance":round(d,2),"time":round(time.perf_counter()-t0,4),"color":"#8e44ad"}
        tick("QAOA ✓")

    if use_qa:
        with st.spinner("Quantum Annealing (QUBO)..."):
            t0 = time.perf_counter()
            r, d, energy_curve = run_quantum_annealing(G)
            st.session_state.energy_curve = energy_curve
            results["Quantum Anneal"] = {"route":r,"distance":round(d,2),"time":round(time.perf_counter()-t0,4),"color":"#e74c3c"}
        tick("Quantum Annealing ✓")

    if use_grv:
        with st.spinner("Grover Search..."):
            t0 = time.perf_counter()
            r, d, grover_info = run_grover(G, shots=shots)
            st.session_state.grover_info = grover_info
            results["Grover"] = {"route":r,"distance":round(d,2),"time":round(time.perf_counter()-t0,4),"color":"#1abc9c"}
        tick("Grover ✓")

    st.session_state.results = results
    prog.empty()
    st.success("✅ All selected algorithms completed!")

elif run_btn:
    st.warning("⚠️ Build a graph first.")

# ── Display Results ────────────────────────────────────────────────────────────
if st.session_state.results:
    results = st.session_state.results
    optimal = results.get("Brute Force", {}).get("distance")
    st.divider(); st.subheader("📊 Results")

    cols = st.columns(len(results))
    for col, (algo, data) in zip(cols, results.items()):
        with col:
            acc = accuracy_vs_optimal(data["distance"], optimal) if optimal else "—"
            st.metric(algo, f"{data['distance']} km", f"{data['time']}s · {acc}")

    st.divider(); st.subheader("🗺️ Route Visualizations")
    cols2 = st.columns(2)
    for i, (algo, data) in enumerate(results.items()):
        with cols2[i % 2]:
            fig, ax = plt.subplots(figsize=(5, 4))
            draw_graph(G, route=data["route"], ax=ax, show=False,
                       title=f"{algo} | {data['distance']} km")
            st.pyplot(fig); plt.close(fig)
            st.caption(f"`{format_route(data['route'], G)}`")

    st.divider(); st.subheader("📋 Comparison Table")
    rows = []
    for algo, data in results.items():
        rows.append({"Algorithm": algo, "Distance (km)": data["distance"],
                     "Time (s)": data["time"],
                     "vs Optimal": accuracy_vs_optimal(data["distance"], optimal) if optimal else "—",
                     "Route": format_route(data["route"], G)})
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

    st.divider(); st.subheader("📈 Distance Comparison")
    fig, ax = plt.subplots(figsize=(9, 4))
    algos = list(results.keys()); dists = [results[a]["distance"] for a in algos]
    colors = [results[a].get("color","#3498db") for a in algos]
    bars = ax.bar(algos, dists, color=colors, edgecolor="black", alpha=0.85)
    ax.bar_label(bars, fmt="%.1f", padding=3)
    ax.set_ylabel("Distance (km)"); ax.set_title("Algorithm Distance Comparison")
    st.pyplot(fig); plt.close(fig)

    st.divider(); st.subheader("🧮 Complexity Analysis")
    comp = complexity_table()
    st.dataframe(pd.DataFrame(list(comp.items()), columns=["Algorithm","Complexity"]), use_container_width=True)

    st.divider(); st.subheader("⚛️ Quantum Algorithm Details")
    tabs = st.tabs(["QAOA", "Quantum Annealing", "Grover Search"])

    with tabs[0]:
        if st.session_state.qaoa_info:
            info = st.session_state.qaoa_info
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"**p-layers:** {info['p_layers']}")
                st.markdown(f"**γ:** `{[round(g,3) for g in info['gamma']]}`")
                st.markdown(f"**β:** `{[round(b,3) for b in info['beta']]}`")
            with c2:
                fig, ax = plt.subplots(figsize=(5, 3))
                ax.plot(info["convergence"], color="#8e44ad", linewidth=2, marker="o", markersize=4)
                ax.set_xlabel("Iteration"); ax.set_ylabel("<H> Cost")
                ax.set_title("QAOA Convergence"); ax.grid(True, alpha=0.3)
                st.pyplot(fig); plt.close(fig)
            stats = quantum_circuit_stats(info["counts"])
            st.text(f"Unique states: {stats['unique_states']} | Entropy: {stats['entropy_bits']:.3f} bits")
            fig, ax = plt.subplots(figsize=(9, 3))
            top = sorted(info["counts"].items(), key=lambda x:-x[1])[:10]
            total = sum(info["counts"].values())
            ax.bar([f"|{s}>" for s,_ in top], [c/total for _,c in top], color="#8e44ad", edgecolor="black")
            ax.set_ylabel("Probability"); plt.xticks(rotation=45, ha="right")
            ax.set_title("QAOA State Probabilities")
            st.pyplot(fig); plt.close(fig)

    with tabs[1]:
        if st.session_state.energy_curve:
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**QUBO formulation:** binary variable x(i,t) = city i at time t")
                st.markdown("Penalties enforce valid routes; transverse field decays → energy minimisation")
            with c2:
                fig, ax = plt.subplots(figsize=(5, 3))
                ec = st.session_state.energy_curve
                ax.plot(ec, color="#e74c3c", linewidth=1.5)
                ax.fill_between(range(len(ec)), ec, alpha=0.2, color="#e74c3c")
                ax.set_xlabel("Iteration"); ax.set_ylabel("QUBO Energy")
                ax.set_title("Annealing Energy Curve"); ax.grid(True, alpha=0.3)
                st.pyplot(fig); plt.close(fig)

    with tabs[2]:
        if st.session_state.grover_info:
            info = st.session_state.grover_info
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f"Classical complexity: `{info['classical_complexity']}`")
                st.markdown(f"Quantum complexity: `{info['speedup']}`  **(quadratic speedup)**")
                st.info(f"Oracle target state: `|{info['target_state']}⟩`")
            with c2:
                fig, ax = plt.subplots(figsize=(5, 3))
                top = sorted(info["counts"].items(), key=lambda x:-x[1])[:10]
                total = sum(info["counts"].values())
                ax.bar([f"|{s}>" for s,_ in top], [c/total for _,c in top],
                       color="#1abc9c", edgecolor="black")
                ax.set_ylabel("Probability"); plt.xticks(rotation=45, ha="right")
                ax.set_title("Grover — Amplified State Probabilities")
                st.pyplot(fig); plt.close(fig)

st.divider()
st.markdown("<center><small>⚛️ Hybrid Quantum-Classical Route Optimization · Qiskit + Streamlit</small></center>",
            unsafe_allow_html=True)