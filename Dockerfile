FROM python:3.11-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LIVE_LLM=0 PORT=8077
WORKDIR /campaign
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY scripts/demo.txt ./
RUN pip install --no-cache-dir -r demo.txt
COPY src/ src/
COPY config/ config/
COPY app/ app/
COPY snapshot/ snapshot/
COPY FREEZE.json ./
RUN mkdir work && chown 1000 work && python -B -m src.planner.portable
USER 1000
CMD ["python","-B","-m","app.app"]
