FROM node:26-alpine@sha256:86e5f875d14818ce8131f24a3e8936c20694140045b8f03b645e60534852424e AS web
WORKDIR /src
COPY package*.json ./
RUN npm ci --no-fund --no-audit
COPY src ./src
COPY public ./public
COPY vite.config.js index.html tsconfig.json ./
RUN npm run build

FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 bouffe && mkdir /data && chown bouffe /data
COPY app.py manage.py cookbook.py bouffe_client.py import_recipe.py search.py ./
COPY bouffe/ ./bouffe/
COPY contracts ./contracts
COPY prompts ./prompts
COPY --from=web /src/dist ./dist
ENV BOUFFE_DATA=/data BOUFFE_BIND=0.0.0.0 BOUFFE_DESKTOP=0 PYTHONDONTWRITEBYTECODE=1
USER bouffe
CMD ["python","manage.py","serve"]
