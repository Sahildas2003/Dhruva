FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DHRUVA_HOSTED=1
RUN groupadd --system dhruva && useradd --system --gid dhruva --create-home dhruva
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=dhruva:dhruva *.py ./
COPY --chown=dhruva:dhruva views/ views/
COPY --chown=dhruva:dhruva assets/ assets/
COPY --chown=dhruva:dhruva .streamlit/config.toml .streamlit/config.toml
USER dhruva
EXPOSE 8080
CMD ["sh", "-c", "exec streamlit run app.py --server.address=0.0.0.0 --server.port=${PORT:-8080} --server.headless=true"]
