FROM node:24-bookworm-slim AS web
WORKDIR /build
ENV NEXT_TELEMETRY_DISABLED=1 NEXT_PUBLIC_GUEST_DEMO=1
RUN --mount=type=secret,id=ca_bundle NODE_EXTRA_CA_CERTS=/run/secrets/ca_bundle npm install -g pnpm@11.25.0
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
RUN --mount=type=secret,id=ca_bundle NODE_EXTRA_CA_CERTS=/run/secrets/ca_bundle pnpm install --frozen-lockfile
COPY apps/web apps/web
COPY packages/contracts/api.d.ts packages/contracts/
RUN WTE_STANDALONE=1 pnpm build

FROM python:3.12-slim-bookworm AS api
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv
WORKDIR /service
COPY apps/api/pyproject.toml apps/api/uv.lock ./
RUN --mount=type=secret,id=ca_bundle,target=/etc/ssl/certs/ca-certificates.crt uv sync --system-certs --frozen --no-dev

FROM python:3.12-slim-bookworm
WORKDIR /service
COPY --from=api /service/.venv .venv
COPY --chmod=755 apps/api/app app
COPY --from=web /usr/local/bin/node /usr/local/bin/node
COPY --from=web /build/apps/web/.next/standalone/ ./
COPY --from=web /build/apps/web/.next/static apps/web/.next/static
COPY --from=web --chmod=755 /build/apps/web/public apps/web/public
COPY --chmod=755 scripts/serve-demo.sh /service/serve-demo.sh
RUN mkdir -p /state apps/web/.next/cache && chown 65532:65532 /state apps/web/.next/cache
ENV PORT=3000 NEXT_TELEMETRY_DISABLED=1 NODE_ENV=production \
    GROUP_DB_PATH=/state/groups.db ACCOUNT_DB_PATH=/state/accounts.db
USER 65532:65532
EXPOSE 3000
CMD ["/bin/bash", "/service/serve-demo.sh"]
