#!/usr/bin/env bash
# USAM — Let's Encrypt SSL via Certbot (requires DNS already pointing to this host).
set -euo pipefail
DOMAIN="${DOMAIN:-yourdomain.com}"
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d "$DOMAIN" -d "www.$DOMAIN" --non-interactive --agree-tos \
     -m "admin@$DOMAIN" --redirect
# Certbot installs a systemd timer for auto-renewal; verify:
sudo systemctl list-timers | grep certbot || true
echo "==> SSL configured for $DOMAIN"
