# Candidate: build on approved OCI builder; promote by digest after H200 acceptance.
FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN python -m pip install --no-cache-dir 'emu-sv==2.9.1' 'emu-mps==2.9.1' \
    && python -m pip check \
    && python -m pip freeze > /opt/python-packages.txt
COPY runners/pasqal-gpu/smoke.py /opt/quantum-workflows/smoke.py
RUN useradd --create-home --uid 1000 runner
USER runner
WORKDIR /work
