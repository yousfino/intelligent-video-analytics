FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json tsconfig.json index.html ./
RUN npm ci --no-audit --no-fund
COPY src ./src
RUN npm run build
FROM nginx:1.28-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

