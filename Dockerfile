FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# tesseract + persian pack
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr \
        tesseract-ocr-fas \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt requirements-vision.txt ./
# yolo/easyocr are huge, only with --build-arg VISION_EXTRAS=1
ARG VISION_EXTRAS=0
RUN pip install -r requirements.txt \
    && if [ "$VISION_EXTRAS" = "1" ]; then pip install -r requirements-vision.txt; fi

COPY . .

RUN mkdir -p data temp logs

CMD ["python", "bot.py"]
