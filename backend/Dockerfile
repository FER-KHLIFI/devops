FROM python:3.12-slim
# Apply Debian security updates available at build time (Trivy: fixable CVEs).
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
# pip is removed once dependencies are installed: its vendored components (bom.cdx.json)
# were reported by Trivy and are useless at runtime.
RUN pip install --no-cache-dir --upgrade pip "setuptools>=78.1.1" \
    && pip install --no-cache-dir -r requirements.txt \
    && pip uninstall -y pip
COPY main.py store.py ./
COPY static ./static
# Unprivileged runtime user; the SQLite volume is mounted on /data.
RUN useradd --system --uid 10001 --home-dir /app accessnode \
    && mkdir -p /data && chown accessnode /data
USER accessnode
ENV ACCESSNODE_DB=/data/accessnode.db PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys;sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2).status==200 else 1)"
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
