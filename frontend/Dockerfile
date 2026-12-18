FROM node:18-alpine AS build
WORKDIR /app
# 使用 lockfile 保证构建可复现（P2-05）：npm ci 严格按 package-lock.json 安装
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
# 容器内 nginx 配置：/api 反代到 backend:8000，并对 SPA 深链接回退 index.html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]