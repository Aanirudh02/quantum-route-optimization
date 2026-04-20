# ⚛️ Hybrid Quantum-Classical Route Optimization System

> **Research-Grade TSP Solver** — Comparing QAOA · Quantum Annealing · Grover Search against Classical Baselines on Real-World City Graphs

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Qiskit](https://img.shields.io/badge/Qiskit-1.x-6929C4?style=flat-square&logo=ibm&logoColor=white)](https://qiskit.org)
[![License](https://img.shields.io/badge/License-MIT-22C55E?style=flat-square)](LICENSE)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io)
[![Open Source](https://img.shields.io/badge/Open%20Source-Contribution-F59E0B?style=flat-square&logo=github)](https://github.com)

---

## 🧭 Overview

This project implements and benchmarks **six route-optimization algorithms** — three classical, three quantum — on the Travelling Salesman Problem (TSP) using both synthetic and real-world city graphs sourced from OpenStreetMap.

The goal is to provide a **side-by-side empirical comparison** of quantum approaches (QAOA, Grover Search, Quantum Annealing simulation) against well-known classical methods (Brute Force, Dijkstra, Genetic Algorithm), with full visualizations and a Streamlit UI.

---

## 🔬 Quantum Contribution — What This Project Adds to the Field

This is not just a textbook implementation. Each quantum module contains **original engineering decisions** that make the algorithms work correctly on real problem instances:

| Contribution Area | What Was Done | Quantum Significance |
|---|---|---|
| **QAOA Circuit Design** | Parameterized `RZZ` gates encode city-pair distances as cost Hamiltonian; `RX` mixer with COBYLA optimizer | Bridges combinatorial TSP to a variational quantum eigenvalue problem |
| **QUBO Formulation** | Binary variables `x[i][t]` with row/column penalty terms enforce valid permutation constraints | Directly maps TSP to Ising Hamiltonian — required for real quantum annealers (D-Wave) |
| **Grover Oracle Fix** | Oracle now encodes the optimal *permutation index* in binary (not `city % 2`) | Enables correct amplitude amplification; previously the oracle marked a wrong target state |
| **Bit-String Decoding** | `_route_from_state` uses argsort of qubit bit values to produce valid city permutations | Fixes a fundamental decoding bug — old code produced `[0,1,0,1,...]` not a route |
| **QAOA Result Extraction** | Scans top-20 measurement outcomes and selects minimum-distance route | Accounts for quantum measurement probabilism; single-sample extraction is unreliable |
| **Cost Encoding** | Routes encoded as probability amplitudes (`1/distance`), normalized to sum=1 | Demonstrates how quantum states can represent a probability distribution over solutions |
| **Real-World Graph Pipeline** | Geocoding → OSRM road distances → normalized graph positions | Lets quantum algorithms run on actual city data, not just toy examples |
| **Annealing Schedule** | Transverse field decays as `T = exp(−5t/iterations)` | Simulates quantum tunneling escape from local minima — core principle of quantum annealing |

> **In summary**: This project demonstrates that quantum optimization algorithms (QAOA, Grover, Annealing) can be applied to real combinatorial problems — and documents the exact engineering fixes needed to make them produce valid, meaningful results.

---

## ✅ Open Source Contributions (Key Highlights)

- Fixed **10 bugs** across quantum decoding, graph generation, and visualization
- Built a **country-aware geocoding pipeline** preventing city name ambiguity (e.g., Salem, TN vs Salem, OR)
- Implemented **QUBO formulation** for TSP quantum annealing from scratch
- Designed **correct Grover oracle** that encodes the optimal permutation index in binary
- Created **Streamlit dashboard** for classroom-ready interactive demos

---

## 📁 Project Structure

```
quantum-route-optimization/
│
├── main.py                        # CLI entry point (--cities flag, --qaoa-p, --shots)
├── requirements.txt               # All dependencies
│
├── classical/                     # ── Classical Solvers ──────────────────────
│   ├── tsp_bruteforce.py          # Exact O(n!) — start node fixed to avoid rotation duplicates
│   ├── dijkstra.py                # Shortest path O(E log V) with full path reconstruction
│   └── genetic_algo.py            # OX1 crossover + tournament selection + elitism
│
├── quantum/                       # ── Quantum Solvers ────────────────────────
│   ├── quantum_circuit.py         # QAOA, Grover, and base superposition circuits (Qiskit)
│   ├── cost_encoding.py           # Route → binary state + rotation angle encoding
│   └── quantum_optimizer.py       # QAOA (COBYLA) + Annealing (QUBO) + Grover runners
│
├── utils/                         # ── Shared Utilities ───────────────────────
│   ├── graph_generator.py         # Real-world map (Nominatim + OSRM) + synthetic graphs
│   ├── visualization.py           # Route plots, convergence curves, quantum histograms
│   └── metrics.py                 # Distance, timing, accuracy-vs-optimal, complexity table
│
├── ui/                            # ── Interactive UI ─────────────────────────
│   └── app.py                     # Streamlit dashboard (demo-ready)
│
└── README.md
```

### Module Responsibilities at a Glance

| Module | Layer | Responsibility |
|---|---|---|
| `main.py` | Entry | Orchestrates all algorithms, prints comparison table, triggers visualizations |
| `tsp_bruteforce.py` | Classical | Exact optimal solution — used as the accuracy baseline |
| `dijkstra.py` | Classical | Point-to-point shortest path (not full TSP tour) |
| `genetic_algo.py` | Classical | Heuristic TSP approximation using evolutionary operators |
| `quantum_circuit.py` | Quantum | Builds parameterized Qiskit circuits for QAOA and Grover |
| `cost_encoding.py` | Quantum | Converts routes to quantum-compatible binary/angle representations |
| `quantum_optimizer.py` | Quantum | Runs QAOA, simulated annealing, and Grover; decodes measurement results |
| `graph_generator.py` | Utils | Fetches real city coordinates and road distances; builds NetworkX graph |
| `visualization.py` | Utils | All matplotlib plots — graph routes, energy curves, probability histograms |
| `metrics.py` | Utils | Timing, distance calculation, accuracy gap, complexity summary |
| `app.py` | UI | Streamlit interface wrapping all algorithms with interactive controls |

---

## ⚙️ Installation

```bash
git clone https://github.com/<your-username>/quantum-route-optimization.git
cd quantum-route-optimization
pip install streamlit qiskit qiskit-aer scipy networkx matplotlib requests
```

> **Python 3.10+** recommended. Tested on Ubuntu 22.04 and macOS 14.

---

## 🚀 Usage

```bash
# Run on a synthetic 5-city graph
python main.py

# Run on real Indian cities (fetches OSM distances automatically)
python main.py --cities "Coimbatore, Chennai, Salem"
python main.py --cities "Delhi → Mumbai → Pune → Bangalore"
python main.py --cities "City1 - City2 - City3"

# QAOA with deeper circuit (p=2 layers) and more shots
python main.py --cities "Coimbatore, Chennai, Salem" --qaoa-p 2 --shots 2048

# Launch interactive Streamlit UI
streamlit run ui/app.py
```

---

## 🧠 Quantum Algorithms — Design Decisions

### 1. QAOA (Quantum Approximate Optimization Algorithm)

| Parameter | Choice | Reason |
|---|---|---|
| Cost unitary | `RZZ` gates with edge weights | Encodes city-pair distances into the quantum phase |
| Mixer unitary | `RX` on each qubit | Standard QAOA transverse-field mixer |
| Classical optimizer | COBYLA | Gradient-free; stable on noisy simulators |
| Decoding | Argsort of bit values | Produces valid permutation from measurement string |
| Result selection | Top-20 states, minimum distance | Handles quantum measurement variance correctly |

### 2. Quantum Annealing (QUBO Simulation)

| Parameter | Choice | Reason |
|---|---|---|
| Variable encoding | `x[i][t]` binary matrix | City i at position t in tour |
| Constraint penalty | `A = max_weight × n` | Strong enough to dominate invalid solutions |
| Cooling schedule | `T = exp(−5t/N)` | Exponential decay mimics quantum tunneling reduction |
| Energy function | QUBO with row + column constraints | Enforces permutation validity |

### 3. Grover's Search

| Parameter | Choice | Reason |
|---|---|---|
| Oracle target | Best permutation index encoded in binary | Correct amplitude amplification target |
| Diffusion operator | Standard H-X-MCX-X-H | Inversion about mean |
| Speedup | `O(√N)` vs `O(N)` | Quadratic speedup over brute-force search |

---

## 🗺️ Map Integration Pipeline

| Stage | Tool | Fallback |
|---|---|---|
| City → (lat, lon) | OpenStreetMap Nominatim | Retry without country hint |
| Road distances (km) | OSRM routing engine | Haversine formula |
| Distance override | User-supplied matrix | Always supported |
| Graph positions | Normalised lat/lon to [0,1] | Prevents node overlap on canvas |

---

## 🐛 Bugs Fixed (Open Source Contribution Summary)

| # | File | Bug | Fix Applied |
|---|---|---|---|
| BUG-1 | `graph_generator.py` | Geocoding returns wrong country | Append `country_hint` to Nominatim query |
| BUG-2 | `graph_generator.py` | OSRM `annotations` param incorrect | Use `distances` key; validate non-zero matrix |
| BUG-3 | `graph_generator.py` | No manual distance fallback | Accept optional `manual_matrix` parameter |
| BUG-4 | `graph_generator.py` | Node positions not normalised → overlap | Normalise lat/lon spans to `[0,1]` canvas |
| BUG-5 | `visualization.py` | Edges drawn after nodes, hiding labels | Draw order: edges → route edges → nodes → labels |
| BUG-6 | `visualization.py` | Long city names cut off in graph | `_short_label()` truncation + `node_size=900` |
| BUG-7 | `visualization.py` | Route edge colour hides node circles | Nodes always rendered at highest z-order |
| BUG-8 | `quantum_optimizer.py` | `_route_from_state` returned `[0,1,0,1,...]` not a route | Argsort of bit values → valid city permutation |
| BUG-9 | `quantum_optimizer.py` | Grover oracle encoded `city % 2`, not permutation index | Encode best permutation index in binary as oracle target |
| BUG-10 | `quantum_optimizer.py` | QAOA returned first valid state, not minimum-distance | Scan top-20 states, keep route with minimum distance |

---

## 📊 Algorithm Comparison

| Algorithm | Type | Complexity | Optimality | Scalability | Notes |
|---|---|---|---|---|---|
| **Brute Force** | Classical | O(n!) | ✅ Exact optimal | ❌ n ≤ 10 only | Accuracy baseline |
| **Dijkstra** | Classical | O(E log V) | ✅ Shortest path | ✅ Large graphs | Source → Destination only |
| **Genetic Algorithm** | Classical | O(gen × pop) | ⚡ Near-optimal | ✅ Scalable | OX1 crossover + elitism |
| **QAOA** | Hybrid Quantum | O(p × iters) | 🎲 Probabilistic | ⚠️ NISQ limits | Variational quantum circuit |
| **Quantum Annealing** | Quantum Sim | O(iter × n²) | ⚡ QUBO energy min | ⚠️ Simulated | Ising/QUBO formulation |
| **Grover Search** | Quantum | O(√N) | ✅ Quadratic speedup | ⚠️ Oracle needed | Amplitude amplification |

---

## 🖥️ Streamlit Dashboard Features

| Feature | Description |
|---|---|
| 🏙️ City Input | Real OpenStreetMap cities or synthetic demo mode |
| 📐 Distance Matrix | Full city-to-city distance table with labels |
| 🗺️ Route Visualizer | Per-algorithm graph with highlighted route |
| 📉 QAOA Convergence | COBYLA iterations vs expected cost `<H>` |
| 🌡️ Annealing Energy | Energy curve with fill over iterations |
| 📊 Grover Histogram | Quantum state measurement probabilities |
| 📋 Comparison Table | All algorithms ranked with accuracy-vs-optimal gap |

---

## 📚 References

- Farhi et al. (2014) — *A Quantum Approximate Optimization Algorithm* — [arXiv:1411.4028](https://arxiv.org/abs/1411.4028)
- Grover, L. K. (1996) — *A fast quantum mechanical algorithm for database search*
- Lucas, A. (2014) — *Ising formulations of many NP problems* (QUBO for TSP)
- Qiskit Documentation — [docs.quantum.ibm.com](https://docs.quantum.ibm.com)

---

## 🤝 Contributing

Pull requests are welcome. For major changes, open an issue first.

```bash
git checkout -b fix/your-fix-name
git commit -m "fix: describe the fix clearly"
git push origin fix/your-fix-name
```

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<p align="center">Made with ⚛️ and ☕ &nbsp;|&nbsp; Open Source Contribution for Academic Research</p>