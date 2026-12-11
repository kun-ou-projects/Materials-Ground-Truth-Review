
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libgl1 \
        libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY visualization/requirements.txt /tmp/requirements.txt

RUN pip install --no-cache-dir \
    -r /tmp/requirements.txt

COPY visualization/ /app/visualization/

COPY new_prompt/cpmp_prompts_schemas.py \
     /app/new_prompt/cpmp_prompts_schemas.py

COPY .streamlit/config.toml \
     /app/.streamlit/config.toml

EXPOSE 8501

CMD ["python", "-m", "streamlit", "run", \
     "visualization/main_app.py", \
     "--server.address=0.0.0.0", \
     "--server.port=8501", \
     "--server.headless=true"]
