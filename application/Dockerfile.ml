FROM pytorch/pytorch:2.4.1-cuda12.4-cudnn9-runtime

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    SONG_DETECTIVE_MODEL_STACK=mert,muq,clap \
    SONG_DETECTIVE_MODEL_DEVICE=cuda \
    HF_HOME=/models/huggingface

WORKDIR /app

COPY requirements.txt requirements-ml.txt ./
RUN python -m pip install --upgrade pip && python -m pip install -r requirements-ml.txt

COPY song_detective ./song_detective
COPY scripts ./scripts

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "song_detective.api:app", "--host", "0.0.0.0", "--port", "8000"]
