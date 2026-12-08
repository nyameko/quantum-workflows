"""Credential-free Rydberg blockade GPU acceptance, one Slurm GPU per run."""
import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import torch
from pulser import ConstantWaveform, MockDevice, Pulse, RampWaveform, Register, Sequence

p = argparse.ArgumentParser()
p.add_argument("--engine", choices=["sv", "mps"], required=True)
p.add_argument("--output", type=Path, required=True)
args = p.parse_args()
if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
    raise RuntimeError("Expected exactly one accessible CUDA GPU")
torch.manual_seed(42)
np.random.seed(42)
register = Register.from_coordinates([(-7, 0), (0, 0), (7, 0)], prefix="q")
seq = Sequence(register, MockDevice)
seq.declare_channel("rydberg", "rydberg_global")
omega = 2 * np.pi
seq.add(Pulse(ConstantWaveform(3000, omega),
              RampWaveform(3000, -3 * omega, 3 * omega), 0), "rydberg")
if args.engine == "sv":
    from emu_sv import SVBackend, SVConfig
    backend = SVBackend(seq, config=SVConfig(gpu=True))
else:
    from emu_mps import MPSBackend, MPSConfig
    backend = MPSBackend(seq, config=MPSConfig(num_gpus_to_use=1))
torch.cuda.reset_peak_memory_stats()
start = time.monotonic()
result = backend.run()
torch.cuda.synchronize()
counts = dict(result.final_bitstrings)
peak = torch.cuda.max_memory_allocated()
valid = bool(counts and max(counts, key=counts.get) == "101" and peak > 0)
args.output.write_text(json.dumps({
    "engine": args.engine, "counts": counts, "gpu": torch.cuda.get_device_name(0),
    "peak_cuda_bytes": peak, "seconds": time.monotonic() - start,
    "job_id": os.getenv("SLURM_JOB_ID"), "scientific_check_passed": valid
}, default=str, indent=2) + "\n")
if not valid:
    raise SystemExit("Pasqal GPU or Rydberg blockade acceptance failed")
