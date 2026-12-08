# H200 multimodal simulator candidate

This is a **candidate**, not a validated production deployment. Existing Aer GPU runner is reused. Pasqal SV/MPS are colocated in one vendor image at matching emulator versions; IQM is independent. Python 3.12 is deliberately selected for the two new vendor images to reduce binary-wheel compatibility risks. Do not install any vendor libraries into the host Python.

## Preflight (on the approved Axis access path)
Run these read-only commands:
```sh
hostname -f
nvidia-smi --query-gpu=index,uuid,pci.bus_id,minor_number,memory.total,driver_version --format=csv
nvidia-smi topo -m
nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv
sinfo -Nel
scontrol show config | grep -E 'GresTypes|TaskPlugin|AccountingStorageTRES|JobAcctGatherType'
scontrol show node
module --version
module avail
apptainer version
findmnt -T "$HOME"
```
Confirm the native per-user Slurm path (P0), accounting and device enforcement (P1), and Axis-approved stage-in/out (P3). Do not restart slurmd or change live GPU ownership from this document. Record the approved four science GPU UUIDs and corresponding device minors privately. Slurm must expose exactly those four as allocatable GRES, and unallocated/inference devices must be denied at the device-cgroup level (including outside Slurm; restrict direct compute login). A manually selected GRES subset with autodetect disabled is supported, but omission alone is not proof of isolation. Enforce independent device restrictions on inference services as well. Test direct device access, not only CUDA_VISIBLE_DEVICES or nvidia-smi output.

## OCI build and promotion
Use approved builder with sufficient scratch; never build on an active compute GPU job. Build from repository root:
```sh
docker build -f runners/qiskit-aer-gpu/Dockerfile -t qc-ibm:candidate .
docker build -f runners/pasqal-gpu/Dockerfile -t qc-pasqal:candidate .
docker build -f runners/iqm-gpu/Dockerfile -t qc-iqm:candidate .
```
Review resolved packages, GPU wheel selection, vulnerability/SBOM report and the exact base image digest. Tag and push to the approved registry, then use only digest refs on the approved site:
```sh
apptainer pull vendor.sif docker://REGISTRY/IMAGE@sha256:DIGEST
sha256sum vendor.sif > vendor.sif.sha256
```
Publish SIFs and checksum sidecars with admin-owned, read-only permissions in approved site storage (e.g. /opt/quantum/images). Preserve OCI digest and package manifest beside each SIF. This candidate is not a complete dependency lock. IQM depends on the CPU Aer distribution metadata; install its matched GPU distribution last and require GPU metadata during acceptance. If the versions conflict or no wheel exists, resolve/build a compatible pair rather than bypassing checks. No provider credentials in images.

## Lmod
Site administrator creates four versioned Lua modulefiles under the existing site module tree, for example quantum/ibm/0.18.2.lua, quantum/pasqal-sv/2.9.1.lua, quantum/pasqal-mps/2.9.1.lua and quantum/iqm/37.0.0.lua. Example content (adapt the image name/path per engine):
```lua
help([[Candidate GPU simulator; launch through native Slurm only.]])
whatis("Quantum simulation: Pasqal Emu-SV")
family("quantum_simulator")
local image = "/opt/quantum/images/pasqal-2.9.1.sif"
if not isFile(image) then LmodError("Approved SIF is missing: " .. image) end
setenv("QC_SIM_IMAGE", image)
setenv("QC_SIM_ENGINE", "pasqal-sv")
```
The two Pasqal modules can refer to the same image. No host PYTHONPATH changes. Load the approved site Apptainer module separately if required. Verify module discovery on login and compute nodes; do not assume Axis shares the ACE NFS mount.

## Smoke test
Set SCIENCE_PARTITION to the actual approved partition name. With native researcher identity:
```sh
module purge
module load quantum/pasqal-sv/2.9.1
sbatch --partition="$SCIENCE_PARTITION" slurm/multimodal-gpu-smoke.sbatch
```
Repeat with the other three modules, without overlapping an unverified device allocation. Job output directory is private and includes result JSON, checksum, log and image checksum. Inspect:
```sh
sacct -j JOBID --format=JobID,User,State,ExitCode,Elapsed,AllocTRES,MaxRSS,TRESUsageInAve,TRESUsageInMax
```
GPU accounting availability depends on site Slurm/NVML configuration. Confirm in-job GPU UUIDs and actual CUDA allocations (including denied inference GPU probes), numerical accuracy, no credentials, and result checksums. For IBM verify result aer_metadata.device is GPU; for IQM fail closed on missing GPU metadata; for Pasqal compare SV and MPS sampled distributions and later compare exact observables with a CPU reference. A small Bell/GHZ or blockade run is correctness evidence, not speedup. Run 1/2/4 GPU scaling only for supported backends after acceptance. Pasqal MPS distributes tensors across GPUs; do not assume linear speedup.

## Promotion gates
- No live changes before P0/P1/P3 accepted.
- Candidate images build, import, dependency checks and reviewed immutable digests.
- Unprivileged one-GPU tests pass for all four engines; records include UUIDs, accounting, scientific result, digest, and checksums.
- A researcher cannot access non-allocated devices or another user's jobs/results.
- Add production catalogue entries only after acceptance.
- Roll back by unloading modules and reverting the promoted version; no host package mutation.
