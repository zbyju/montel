FROM node:24 AS build
WORKDIR /app
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml turbo.json ./
COPY apps/web/package.json apps/web/package.json
COPY packages/eslint-config-custom/package.json packages/eslint-config-custom/package.json
COPY packages/tsconfig/package.json packages/tsconfig/package.json
COPY packages/ui/package.json packages/ui/package.json
RUN corepack pnpm install --frozen-lockfile
COPY apps/web/astro.config.mjs apps/web/tsconfig.json apps/web/
COPY apps/web/public apps/web/public
COPY apps/web/src apps/web/src
# Reserve /_astro/ for generated assets. Astro copies public files verbatim.
RUN test ! -e apps/web/public/_astro && corepack pnpm --filter @example/basics build

FROM httpd:2.4 AS runtime
COPY --from=build /app/apps/web/dist/client/ /usr/local/apache2/htdocs/
COPY apps/web/cache.conf /usr/local/apache2/conf/extra/montel-cache.conf
RUN sed -i 's/^#LoadModule deflate_module /LoadModule deflate_module /' conf/httpd.conf \
    && echo 'Include conf/extra/montel-cache.conf' >> conf/httpd.conf \
    && httpd -t
EXPOSE 80
