# Candidate: IQM adapter has its own dependency resolution, isolated from IBM.
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN python -m pip install 'iqm-client[qiskit]==37.0.0' \
    && AER_VERSION="$(python -c 'from importlib.metadata import version; print(version("qiskit-aer"))')" \
    && python -m pip install "qiskit-aer-gpu==${AER_VERSION}" \
    && python -m pip install --force-reinstall --no-deps "qiskit-aer-gpu==${AER_VERSION}" \
    && python -m pip check \
    && python -m pip freeze > /opt/python-packages.txt
COPY runners/iqm-gpu/smoke.py /opt/quantum-workflows/smoke.py
RUN useradd --create-home --uid 1000 runner
USER runner
WORKDIR /work
