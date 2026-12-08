#!/bin/bash
#SBATCH --job-name=jhub-qc-smoke
#SBATCH --time=02:00:00
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --gres=gpu:1
set -euo pipefail
umask 077
: "${SLURM_JOB_ID:?submit using sbatch}"
: "${CUDA_VISIBLE_DEVICES:?no Slurm GPU visibility}"
: "${QC_SIM_IMAGE:?load the approved simulator module}"
: "${QC_SIM_ENGINE:?load the approved simulator module}"
command -v apptainer >/dev/null
test -r "$QC_SIM_IMAGE"
test -r "${QC_SIM_IMAGE}.sha256"
(cd "$(dirname "$QC_SIM_IMAGE")" && sha256sum -c "$(basename "$QC_SIM_IMAGE").sha256")
out="$(mktemp -d "$SLURM_SUBMIT_DIR/qc-${SLURM_JOB_ID}.XXXXXXXX")"
printf '%s\n' "$QC_SIM_IMAGE" > "$out/image-path.txt"
cp "${QC_SIM_IMAGE}.sha256" "$out/image.sha256"
# Explicitly forward scheduler GPU visibility through the clean container environment.
export APPTAINERENV_CUDA_VISIBLE_DEVICES="$CUDA_VISIBLE_DEVICES"
export APPTAINERENV_SLURM_JOB_ID="$SLURM_JOB_ID"
export APPTAINERENV_SLURM_JOB_NAME="$SLURM_JOB_NAME"
export APPTAINERENV_PYTHONNOUSERSITE=1
export APPTAINERENV_OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"
export APPTAINERENV_QISKIT_AER_GPU_IMAGE="$QC_SIM_IMAGE"
case "$QC_SIM_ENGINE" in
  ibm) args=(/opt/quantum-workflows/aer_gpu_run.py --qubits 22 --output /work/result.json) ;;
  pasqal-sv) args=(/opt/quantum-workflows/smoke.py --engine sv --output /work/result.json) ;;
  pasqal-mps) args=(/opt/quantum-workflows/smoke.py --engine mps --output /work/result.json) ;;
  iqm) args=(/opt/quantum-workflows/smoke.py --output /work/result.json) ;;
  *) echo "Unknown simulator engine" >&2; exit 2 ;;
esac
# Run within the batch allocation; Slurm cgroups, not env vars, enforce device access.
cd "$out"
apptainer exec --nv --cleanenv --containall --no-mount hostfs,cwd \
  --bind "$out:/work:rw" --pwd /work "$QC_SIM_IMAGE" \
  python "${args[@]}" | tee "$out/run.log"
test -s "$out/result.json"
(cd "$out" && sha256sum result.json > result.sha256)
printf 'Results: %s\n' "$out"
