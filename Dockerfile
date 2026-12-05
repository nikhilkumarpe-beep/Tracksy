FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATABASE_URL=sqlite+aiosqlite:////var/lib/tracksy/tracksy.db
WORKDIR /srv/tracksy
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home tracksy && install -d -o tracksy /var/lib/tracksy
COPY app ./app
USER tracksy
VOLUME ["/var/lib/tracksy"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health/ready', timeout=3)"
CMD ["sh","-c","python -m app.seed && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
