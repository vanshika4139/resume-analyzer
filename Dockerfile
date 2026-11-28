# Stage 1: build the React frontend
FROM node:20-slim AS fe
WORKDIR /fe
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# Stage 2: Flask backend serving the API and the built frontend
FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/ ./backend/
COPY --from=fe /fe/dist ./frontend/dist
WORKDIR /app/backend
ENV PORT=10000 FLASK_DEBUG=0
EXPOSE 10000
CMD gunicorn app:app --bind 0.0.0.0:${PORT} --workers 1 --timeout 120
