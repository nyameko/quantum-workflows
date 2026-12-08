"""IQM native transpilation and noisy fake-backend GPU acceptance."""
import argparse
import json
import os
from pathlib import Path

from iqm.qiskit_iqm import IQMFakeAdonis
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator

p = argparse.ArgumentParser()
p.add_argument("--output", type=Path, required=True)
args = p.parse_args()
if "GPU" not in AerSimulator().available_devices():
    raise RuntimeError("Aer GPU unavailable")
backend = IQMFakeAdonis()
qc = QuantumCircuit(2, 2)
qc.h(0)
qc.cx(0, 1)
qc.measure([0, 1], [0, 1])
compiled = transpile(qc, backend=backend, seed_transpiler=42)
# IQM forwards run options to Aer. Fail closed if GPU use is not confirmed.
result = backend.run(compiled, shots=4096, device="GPU",
                     method="density_matrix", seed_simulator=42).result()
counts = result.get_counts()
metadata = result.results[0].metadata
correlation = (counts.get("00", 0) + counts.get("11", 0)) / 4096
valid = bool(result.success and sum(counts.values()) == 4096
             and metadata.get("device") == "GPU" and correlation > 0.75)
args.output.write_text(json.dumps({
    "backend": backend.name, "counts": counts, "correlation": correlation,
    "metadata": metadata, "job_id": os.getenv("SLURM_JOB_ID"),
    "scientific_check_passed": valid
}, default=str, indent=2) + "\n")
if not valid:
    raise SystemExit("IQM GPU/noise-model acceptance failed")
