FROM node:20-alpine
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install --legacy-peer-deps || yarn || true
COPY frontend .
RUN npm run build
EXPOSE 3010
CMD ["npm", "start"]
