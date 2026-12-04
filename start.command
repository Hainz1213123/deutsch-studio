#!/bin/bash
cd "$(dirname "$0")" || exit 1
export PATH="/Library/Frameworks/Python.framework/Versions/Current/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if [ -f /etc/ssl/cert.pem ]; then
  export SSL_CERT_FILE="/etc/ssl/cert.pem"
fi

PORT=8765
URL="http://127.0.0.1:${PORT}"

echo "=========================================="
echo "  DeutschStudio — Học Tiếng Đức Thông Minh"
echo "  Đang khởi động tại: ${URL}"
echo "=========================================="

(
  sleep 1.2
  open "${URL}" >/dev/null 2>&1 || true
) &

exec python3 server.py
