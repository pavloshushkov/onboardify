FROM node:22-bookworm-slim

WORKDIR /app

COPY package.json package-lock.json ./
# npm ci may fail when lockfile was generated with a different npm version/platform.
RUN npm install --no-audit --no-fund

COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
