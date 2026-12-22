FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv
WORKDIR /service
COPY pyproject.toml uv.lock ./
RUN --mount=type=secret,id=ca_bundle,target=/etc/ssl/certs/ca-certificates.crt uv sync --system-certs --frozen --no-dev
COPY --chmod=755 app ./app
RUN mkdir /state && chown 65532:65532 /state
ENV GROUP_DB_PATH=/state/groups.db
ENV ACCOUNT_DB_PATH=/state/accounts.db
USER 65532:65532
EXPOSE 8000
CMD [".venv/bin/uvicorn","app.main:app","--host","0.0.0.0"]
