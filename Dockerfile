FROM node:24-alpine AS web
WORKDIR /src
COPY package*.json ./
RUN npm ci --no-fund --no-audit
COPY src ./src
COPY public ./public
COPY vite.config.js index.html tsconfig.json ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 bouffe && mkdir /data && chown bouffe /data
COPY app.py manage.py cookbook.py bouffe_client.py import_recipe.py search.py ./
COPY bouffe/ ./bouffe/
COPY contracts ./contracts
COPY prompts ./prompts
COPY --from=web /src/dist ./dist
ENV BOUFFE_DATA=/data BOUFFE_DESKTOP=0 PYTHONDONTWRITEBYTECODE=1
USER bouffe
CMD ["python","manage.py","serve"]
