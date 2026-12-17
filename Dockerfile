# Two images from one file:
#   web = Nginx with the site, in front of the API copies
#   api = FastAPI, keeps nothing itself, so it can run many times

FROM python:3.13-slim AS runtime
WORKDIR /src
COPY scripts/fetch_pyodide.py .
RUN python fetch_pyodide.py /out/vendor/pyodide

FROM nginx:stable AS web
COPY deploy/nginx-web.conf /etc/nginx/conf.d/default.conf
COPY index.html labs.zip /srv/
COPY assets /srv/assets
COPY --from=runtime /out/vendor /srv/vendor
HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=4 \
  CMD curl -fsS http://127.0.0.1/web-health || exit 1

FROM python:3.13-slim AS api
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY server/requirements.lock .
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
COPY server/alembic.ini ./
COPY server/migrations ./migrations
COPY server/app ./app
RUN useradd --system --uid 10001 --no-create-home course
USER course
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=4 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://localhost:8000/api/health/ready', timeout=4)"]
CMD ["uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
