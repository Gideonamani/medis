# The context is assembled from trusted main only. No candidate code during dependency installation.
FROM node:22-bookworm-slim AS node
FROM python:3.13-bookworm
COPY --from=node /usr/local/bin/node /usr/local/bin/
COPY --from=node /usr/local/lib/node_modules/npm /opt/npm
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libxrender1 libxext6 fontconfig fonts-dejavu-core fonts-liberation && rm -rf /var/lib/apt/lists/*
COPY requirements.lock /tmp/
RUN python -m pip install --no-cache-dir --require-hashes -r /tmp/requirements.lock
COPY package*.json /opt/web/
RUN node /opt/npm/bin/npm-cli.js ci --prefix /opt/web --ignore-scripts --no-audit --no-fund
COPY export.py /opt/
WORKDIR /tmp
USER 1000:1000
ENV HOME=/tmp
# A disposable copy allows the normal geometry cache to write without writing back to the runner.
ENTRYPOINT ["sh", "-ec", "cp -R /candidate /tmp/src; cd /tmp/src; mkdir -p .cache; cp -R /engine-cache .cache/cad-geometry; ln -s /opt/web/node_modules tools/web-export/node_modules; python -u /opt/export.py --out /tmp/out \"$@\" >&2; cat /tmp/out/model.glb.gz", "export"]
