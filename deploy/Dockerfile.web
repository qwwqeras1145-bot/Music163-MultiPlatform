# 使用预构建的前端静态文件（需先在本地执行 npm run build）
FROM nginx:alpine

COPY dist /usr/share/nginx/html
COPY nginx-web.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
