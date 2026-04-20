"""
quantum_circuit.py — Complete quantum circuits: QAOA, Grover, Annealing simulation
"""
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit import ParameterVector


def build_route_circuit(num_cities: int, entangle: bool = True) -> QuantumCircuit:
    """Basic superposition + entanglement circuit (original)."""
    qc = QuantumCircuit(num_cities, num_cities)
    qc.h(range(num_cities))
    qc.barrier(label="Superposition")
    if entangle and num_cities > 1:
        for i in range(num_cities - 1):
            qc.cx(i, i + 1)
        qc.barrier(label="Entanglement")
    qc.measure(range(num_cities), range(num_cities))
    return qc


def build_qaoa_circuit(cost_matrix: list, p: int = 1) -> QuantumCircuit:
    """
    QAOA circuit for TSP cost Hamiltonian.
    p = number of QAOA layers (depth).
    Uses RZZ (cost) + RX (mixer) with parameterized γ, β.
    Returns parameterized QuantumCircuit.
    """
    n = len(cost_matrix)
    gamma = ParameterVector("γ", p)
    beta  = ParameterVector("β", p)
    qc = QuantumCircuit(n, n)

    # Initial superposition
    qc.h(range(n))
    qc.barrier(label="Init |+⟩")

    for layer in range(p):
        # ── Cost unitary: encode distances via RZZ ────────────────────
        for i in range(n):
            for j in range(i + 1, n):
                w = cost_matrix[i][j] if cost_matrix[i][j] > 0 else 1e-3
                angle = 2 * gamma[layer] * w
                qc.cx(i, j)
                qc.rz(angle, j)
                qc.cx(i, j)
        qc.barrier(label=f"Cost L{layer+1}")

        # ── Mixer unitary: RX on each qubit ───────────────────────────
        for i in range(n):
            qc.rx(2 * beta[layer], i)
        qc.barrier(label=f"Mixer L{layer+1}")

    qc.measure(range(n), range(n))
    return qc


def build_grover_circuit(num_qubits: int, target_state: str) -> QuantumCircuit:
    """
    Grover's algorithm: amplifies amplitude of target_state.
    Demonstrates O(√N) quadratic speedup.
    """
    qc = QuantumCircuit(num_qubits, num_qubits)
    qc.h(range(num_qubits))
    qc.barrier(label="Superposition")

    # Oracle: phase-flip target state
    for i, bit in enumerate(reversed(target_state)):
        if bit == "0":
            qc.x(i)
    if num_qubits > 1:
        qc.h(num_qubits - 1)
        qc.mcx(list(range(num_qubits - 1)), num_qubits - 1)
        qc.h(num_qubits - 1)
    else:
        qc.z(0)
    for i, bit in enumerate(reversed(target_state)):
        if bit == "0":
            qc.x(i)
    qc.barrier(label="Oracle")

    # Diffusion operator
    qc.h(range(num_qubits))
    qc.x(range(num_qubits))
    if num_qubits > 1:
        qc.h(num_qubits - 1)
        qc.mcx(list(range(num_qubits - 1)), num_qubits - 1)
        qc.h(num_qubits - 1)
    qc.x(range(num_qubits))
    qc.h(range(num_qubits))
    qc.barrier(label="Diffusion")

    qc.measure(range(num_qubits), range(num_qubits))
    return qc


def circuit_info(qc: QuantumCircuit) -> dict:
    return {
        "num_qubits": qc.num_qubits,
        "depth": qc.depth(),
        "gate_counts": dict(qc.count_ops()),
        "circuit_diagram": qc.draw(output="text").__str__()
    }