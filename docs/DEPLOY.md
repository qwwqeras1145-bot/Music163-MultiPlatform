# 服务器部署文档

## 环境要求

- Ubuntu 20.04+ / CentOS 8+ / Debian 11+
- Docker 20.10+
- Docker Compose v2+
- 至少 1GB 内存
- 开放 80 端口（HTTP）

---

## 一、安装 Docker

### Ubuntu / Debian

```bash
# 更新包索引
apt-get update

# 安装依赖
apt-get install -y ca-certificates curl gnupg

# 添加 Docker GPG 密钥
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg

# 添加 Docker 仓库
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" > /etc/apt/sources.list.d/docker.list

# 安装 Docker
apt-get update
apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 启动 Docker
systemctl enable --now docker

# 验证
docker --version
docker compose version
```

### CentOS / RHEL

```bash
yum install -y yum-utils
yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
systemctl enable --now docker
```

---

## 二、部署项目

### 1. 上传代码

```bash
# 在本地打包
tar -czf music163.tar.gz music163-multi-platform/

# 上传到服务器
scp music163.tar.gz root@your-server-ip:/opt/

# 在服务器解压
ssh root@your-server-ip
cd /opt
tar -xzf music163.tar.gz
cd music163-multi-platform
```

或使用 Git：

```bash
cd /opt
git clone https://github.com/your-username/Music163-MultiPlatform.git
cd Music163-MultiPlatform
```

### 2. 配置（可选）

```bash
# 复制配置模板
cp backend/config.example.yaml backend/config.yaml

# 编辑配置（如需配置 MUSIC_U 解锁无损音质）
vim backend/config.yaml
```

### 3. 构建前端（如未预构建）

```bash
cd web
npm install
npm run build
cd ..
```

### 4. 启动服务

```bash
cd deploy
docker compose up -d --build
```

### 5. 验证

```bash
# 查看容器状态
docker compose ps

# 查看日志
docker compose logs -f

# 测试 API
curl http://localhost:8000/api/health
curl http://localhost:8000/api/search?keyword=test

# 测试 Web
curl -I http://localhost:80
```

---

## 三、Nginx 配置说明

项目使用 Docker 内的 Nginx 作为反向代理，配置文件：`deploy/nginx.conf`

```
80端口 → Nginx容器
  /         → Web前端容器（静态文件）
  /api/     → 后端容器（FastAPI :8000）
  /downloads/ → 客户端安装包静态目录
```

如需使用宿主机 Nginx 反向代理到 Docker，配置示例：

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8080;  # Docker Nginx 映射端口
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 四、域名绑定与 HTTPS

### 使用 Caddy（推荐，自动 HTTPS）

```bash
# 安装 Caddy
apt install -y debian-keyring debian-archive-keyring apt-transport-https
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' > /etc/apt/sources.list.d/caddy-stable.list
apt update
apt install caddy

# 配置 Caddyfile
cat > /etc/caddy/Caddyfile << 'EOF'
your-domain.com {
    reverse_proxy localhost:80
}
EOF

systemctl reload caddy
```

### 使用 Certbot + Nginx

```bash
apt install -y certbot python3-certbot-nginx
certbot --nginx -d your-domain.com
```

---

## 五、防火墙配置

### UFW (Ubuntu)

```bash
ufw allow 80/tcp
ufw allow 443/tcp
ufw allow 22/tcp
ufw enable
ufw status
```

### iptables

```bash
iptables -A INPUT -p tcp --dport 80 -j ACCEPT
iptables -A INPUT -p tcp --dport 443 -j ACCEPT
netfilter-persistent save
```

### firewalld (CentOS)

```bash
firewall-cmd --permanent --add-service=http
firewall-cmd --permanent --add-service=https
firewall-cmd --reload
```

---

## 六、常见问题

### 1. 80 端口被占用

```bash
# 查看占用进程
ss -tlnp | grep :80

# 停止系统 Nginx/Apache
systemctl stop nginx
systemctl disable nginx
# 或
systemctl stop apache2
systemctl disable apache2

# 重启 Docker 服务
cd /opt/music163-multi-platform/deploy
docker compose down
docker compose up -d
```

### 2. 容器启动失败

```bash
# 查看日志
docker compose logs backend
docker compose logs web
docker compose logs nginx

# 重新构建
docker compose down
docker compose up -d --build
```

### 3. 后端无法连接网易云 API

- 检查服务器网络是否能访问 music.163.com
- 检查是否需要配置代理
- 查看后端日志：`docker compose logs backend`

### 4. 更新项目

```bash
cd /opt/music163-multi-platform
git pull  # 或重新上传代码
cd web && npm run build && cd ..
cd deploy
docker compose up -d --build
```

---

## 七、客户端安装包托管

将各端客户端安装包放到 `/var/www/downloads/` 目录（Docker volume），Nginx 会自动提供下载：

```bash
# 进入 downloads volume
docker run --rm -v music163-multi-platform_downloads-data:/data -v $(pwd):/backup alpine cp /backup/*.apk /data/

# 或直接在 docker-compose.yml 中挂载宿主机目录
# volumes:
#   - /var/www/downloads:/var/www/downloads
```
