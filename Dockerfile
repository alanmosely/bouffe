FROM node:26-alpine@sha256:86e5f875d14818ce8131f24a3e8936c20694140045b8f03b645e60534852424e AS web
WORKDIR /src
COPY package*.json ./
RUN npm ci --no-fund --no-audit
COPY src ./src
COPY public ./public
COPY vite.config.js index.html tsconfig.json ./
RUN npm run build

FROM python:3.15-slim@sha256:b70a7fb3e60ceaf202ec9643be7d05cfddd334840ec58c54cda64242d743e41d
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
