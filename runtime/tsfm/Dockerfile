FROM python:3.12-slim-bookworm@sha256:b6fca5d7522b5d8adc9c7c6b5715b087088c49217575769e25dfaaf90dcef392
COPY requirements.hashed.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements.txt && pip check
ENV PYTHONUNBUFFERED=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HOME=/opt/hf MPLBACKEND=Agg
WORKDIR /srv

COPY smoke_scientific.py /srv/smoke_scientific.py
RUN python /srv/smoke_scientific.py
