⚛️ Hybrid Quantum-Classical Route Optimization System

Research-Grade TSP Solver — Comparing QAOA · Quantum Annealing · Grover Search against Classical Baselines on Real-World City Graphs

Show Image
Show Image
Show Image
Show Image
Show Image

🧭 Overview
This project implements and benchmarks six route-optimization algorithms — three classical, three quantum — on the Travelling Salesman Problem (TSP) using both synthetic and real-world city graphs sourced from OpenStreetMap.
The goal is to provide a side-by-side empirical comparison of quantum approaches (QAOA, Grover Search, Quantum Annealing simulation) against well-known classical methods (Brute Force, Dijkstra, Genetic Algorithm), with full visualizations and a Streamlit UI.
Key Contributions (Open Source)

✅ 10 bugs fixed across graph generation, quantum decoding, visualization layer ordering, and QAOA optimization loop
✅ Real-world geocoding pipeline with country-aware disambiguation and Haversine fallback
✅ QUBO formulation for quantum annealing with penalty-based constraint encoding
✅ QAOA with COBYLA optimizer, parameterized RZZ cost unitary + RX mixer
✅ Grover oracle that correctly encodes optimal permutation index in binary
✅ Interactive Streamlit dashboard for demo-ready classroom or research presentation


📁 Project Structure
quantum-route-optimization/
│
├── main.py                        # CLI entry point (--cities support)
├── requirements.txt
│
├── classical/
│   ├── tsp_bruteforce.py          # Exact O(n!) — fixes start node to avoid rotation duplicates
│   ├── dijkstra.py                # Shortest path O(E log V) with path reconstruction
│   └── genetic_algo.py            # OX1 crossover + tournament selection + elitism
│
├── quantum/
│   ├── quantum_circuit.py         # QAOA, Grover, and base circuits (Qiskit)
│   ├── cost_encoding.py           # Route → binary state + angle encoding
│   └── quantum_optimizer.py       # QAOA (COBYLA) + Annealing (QUBO) + Grover runners
│
├── utils/
│   ├── graph_generator.py         # Real-world map (Nominatim + OSRM) + synthetic graphs
│   ├── visualization.py           # Route plots, convergence, energy, quantum histograms
│   └── metrics.py                 # Distance, timing, accuracy-vs-optimal, complexity table
│
├── ui/
│   └── app.py                     # Streamlit UI (demo-ready)
└── README.md

⚙️ Installation
bashgit clone https://github.com/<your-username>/quantum-route-optimization.git
cd quantum-route-optimization
pip install streamlit qiskit qiskit-aer scipy networkx matplotlib requests

Python 3.10+ recommended. Tested on Ubuntu 22.04 and macOS 14.


🚀 Usage
bash# Run on a synthetic 5-city graph
python main.py

# Run on real Indian cities (fetches OSM distances)
python main.py --cities "Coimbatore, Chennai, Salem"
python main.py --cities "Delhi → Mumbai → Pune → Bangalore"
python main.py --cities "City1 - City2 - City3"

# QAOA with deeper circuit (p=2 layers)
python main.py --cities "Coimbatore, Chennai, Salem" --qaoa-p 2 --shots 2048

# Launch interactive Streamlit UI
streamlit run ui/app.py

🧠 Quantum Algorithms — Design Decisions
1. QAOA (Quantum Approximate Optimization Algorithm)

Circuit: Parameterized RZZ gates encode pairwise city distances as cost Hamiltonian; RX gates serve as the mixer unitary
Optimizer: COBYLA (gradient-free, suitable for noisy simulation)
Decoding: Bit-string → permutation via argsort of qubit bit values (fixes BUG-8)
Complexity: O(p × optimizer_iterations)

2. Quantum Annealing (QUBO Simulation)

Formulation: Binary variables x[i][t] encode "city i visited at time t"
Penalty terms: Row and column constraints enforce valid permutations (penalty coefficient A = max_weight × n)
Schedule: Transverse field decays as T = exp(−5t/iterations)
Complexity: O(iter × n²)

3. Grover's Search

Oracle: Phase-flips the target state corresponding to the optimal permutation index encoded in binary (fixes BUG-9)
Diffusion: Standard inversion-about-mean operator
Speedup: O(√N) vs classical O(N) unstructured search
Note: Grover finds the optimal route classically first, then demonstrates quantum amplitude amplification behaviour


🗺️ Map Integration Pipeline
StageToolFallbackCity → (lat, lon)OpenStreetMap NominatimRetry without country hintRoad distancesOSRM routing engineHaversine formula (km)Manual overrideUser-supplied distance matrixAlways supported
BUG-1 fix: Country hint appended to geocoding query to prevent ambiguous city resolution (e.g., Salem, Tamil Nadu vs Salem, Oregon).

🐛 Bugs Fixed (Open Source Contribution Summary)
BugFileDescriptionFixBUG-1graph_generator.pyGeocoding returns wrong countryAppend country_hint to Nominatim queryBUG-2graph_generator.pyOSRM annotations param incorrectUse distances key; validate non-zero matrixBUG-3graph_generator.pyNo manual distance fallbackAccept optional manual_matrix parameterBUG-4graph_generator.pyNode positions not normalised → overlapNormalise lat/lon spans to [0,1] canvasBUG-5visualization.pyEdges drawn after nodes, hiding labelsDraw edges → route edges → nodes → labelsBUG-6visualization.pyLong city names cut off_short_label() truncation + larger node sizeBUG-7visualization.pyRoute edge colour hides node circlesNodes always drawn at highest z-orderBUG-8quantum_optimizer.py_route_from_state returned bit array, not permutationUse argsort of bit values → valid city permutationBUG-9quantum_optimizer.pyGrover oracle encoded city % 2, not permutation indexFind best permutation index, encode in binaryBUG-10quantum_optimizer.pyQAOA loop returned first valid state, not minimumScan top-20 states, keep minimum-distance route

📊 Algorithm Comparison
AlgorithmComplexityOptimalityScalabilityNotesBrute ForceO(n!)✅ Exact optimal❌ n ≤ 10Baseline referenceDijkstraO(E log V)✅ Shortest path✅ Large graphsSource→Destination onlyGenetic AlgorithmO(gen × pop)⚡ Near-optimal✅ ScalableOX1 crossover + elitismQAOAO(p × iters)🎲 Probabilistic⚠️ NISQ limitsHybrid quantum-classicalQuantum AnnealingO(iter × n²)⚡ QUBO energy min⚠️ SimulatedQUBO penalty formulationGrover SearchO(√N)✅ Quadratic speedup⚠️ Oracle neededAmplitude amplification

🖥️ Streamlit Dashboard Features

🏙️ Real city input (OpenStreetMap) or synthetic demo mode
📐 Distance matrix display with city labels
🗺️ Per-algorithm route visualization on graph
📉 QAOA convergence chart (COBYLA iterations vs expected cost)
🌡️ Annealing energy curve with fill
📊 Grover state probability histogram
📋 Full comparison table with accuracy-vs-optimal gap


📚 References & Concepts

Farhi et al. (2014) — A Quantum Approximate Optimization Algorithm (arXiv:1411.4028)
Grover, L. K. (1996) — A fast quantum mechanical algorithm for database search
Lucas, A. (2014) — Ising formulations of many NP problems (QUBO for TSP)
Qiskit Documentation — https://docs.quantum.ibm.com


📄 License
MIT License — see LICENSE for details.

<p align="center">
  Made with ⚛️ and ☕ | Open Source Contribution for Academic Research
</p>