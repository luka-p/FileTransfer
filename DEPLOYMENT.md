# Deployment Guide: Django + Channels App on Ubuntu VPS

This guide provides step-by-step instructions to publish your **FileTransfer** application (Django + Channels/WebSockets + SQLite) to an **Ubuntu VPS**.

---

## Architecture Overview
* **Application Server:** Daphne (ASGI runner for WebSockets & HTTP) managed by `systemd`.
* **Reverse Proxy & SSL:** Nginx with Certbot (Let's Encrypt SSL/TLS).
* **Static Files:** WhiteNoise (configured with `STORAGES` for Django 6.1+).
* **Database:** SQLite (`db.sqlite3`).

---

## Phase 1: Local Code Readiness

Your codebase has already been updated with `filetransfer/settings.py` and `requirements.txt`.

### 1. Requirements (`requirements.txt`)
```text
Django>=6.1
daphne
channels
whitenoise
```

### 2. Applied Settings Highlights
* **Environment variables:** Configured for `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS`.
* **WhiteNoise Middleware:** Enabled right below `SecurityMiddleware`.
* **Static Files Storage:** Uses `STATIC_ROOT = BASE_DIR / 'staticfiles'` and `STORAGES` dict.

Make sure to commit and push your code to your repository:
```bash
git add .
git commit -m "Configure settings and dependencies for production deployment"
git push origin main
```

---

## Phase 2: Ubuntu VPS Initial Setup

SSH into your server:
```bash
ssh root@YOUR_SERVER_IP
```

### 1. Install Required Packages
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3-pip python3-venv nginx git certbot python3-certbot-nginx
```

---

## Phase 3: Deploy Application Code

### 1. Clone Code & Setup Virtual Environment
```bash
# Create application directory
sudo mkdir -p /var/www/filetransfer
sudo chown -R $USER:$USER /var/www/filetransfer

# Clone repository
git clone <YOUR_GIT_REPO_URL> /var/www/filetransfer
cd /var/www/filetransfer

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure Production Environment Variables
Create a `.env` file inside `/var/www/filetransfer/.env`:
```bash
SECRET_KEY="generate-a-strong-random-secret-key-here"
DEBUG="False"
ALLOWED_HOSTS="yourdomain.com,www.yourdomain.com,YOUR_SERVER_IP"
CSRF_TRUSTED_ORIGINS="https://yourdomain.com,https://www.yourdomain.com"
```

### 3. Run Migrations & Collect Static Files
```bash
source .venv/bin/activate
export $(cat .env | xargs)

python manage.py migrate
python manage.py collectstatic --noinput
```

---

## Phase 4: Configure Daphne Systemd Service

Create a systemd service file for Daphne:
```bash
sudo nano /etc/systemd/system/daphne.service
```

Paste the following configuration:
```ini
[Unit]
Description=Daphne ASGI Server for FileTransfer
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/var/www/filetransfer
EnvironmentFile=/var/www/filetransfer/.env
ExecStart=/var/www/filetransfer/.venv/bin/daphne -b 127.0.0.1 -p 8000 filetransfer.asgi:application
Restart=always
RestartSec=5s

[Install]
WantedBy=multi-user.target
```
*(Note: Replace `User=ubuntu` with your Linux username if different).*

Start and enable Daphne service:
```bash
sudo systemctl daemon-reload
sudo systemctl start daphne
sudo systemctl enable daphne
sudo systemctl status daphne
```

---

## Phase 5: Configure Nginx Reverse Proxy with WebSockets

Create an Nginx configuration file:
```bash
sudo nano /etc/nginx/sites-available/filetransfer
```

Paste the following block:
```nginx
server {
    server_name yourdomain.com www.yourdomain.com YOUR_SERVER_IP;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;

        # WebSocket support headers
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";

        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable the site and restart Nginx:
```bash
sudo ln -s /etc/nginx/sites-available/filetransfer /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## Phase 6: Enable Free SSL (HTTPS & WSS)

To enable HTTPS and secure WebSockets (`wss://`), run Certbot:

```bash
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

Certbot will automatically update your Nginx configuration to handle HTTPS and SSL certificate auto-renewals!

---

## Maintenance & Monitoring Commands

* **Check Daphne Service Logs:**
  ```bash
  sudo journalctl -u daphne -f
  ```
* **Restart Daphne Service (after code updates):**
  ```bash
  sudo systemctl restart daphne
  ```
* **Check Nginx Access/Error Logs:**
  ```bash
  sudo tail -f /var/log/nginx/error.log
  ```
