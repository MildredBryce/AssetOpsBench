FROM python:3.12-slim-bookworm@sha256:b6fca5d7522b5d8adc9c7c6b5715b087088c49217575769e25dfaaf90dcef392
COPY runtime/base/requirements.lock /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && pip check
COPY src/servers/ /srv/src/servers/
COPY src/couchdb/*.py src/couchdb/collections.json src/couchdb/_design_workorders.json /srv/src/couchdb/
ENV PYTHONPATH=/srv/src PYTHONUNBUFFERED=1
WORKDIR /srv
