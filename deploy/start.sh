#!/bin/bash
set -eu
[[ "$PORT" =~ ^[0-9]{1,5}$ ]] || exit 1
api_port=8001
if [[ "$PORT" == 8001 ]]; then api_port=8002; fi
sed -e "s/__PORT__/$PORT/g" -e "s/__API_PORT__/$api_port/g" /srv/nginx.conf >/tmp/nginx.conf
nginx -t -c /tmp/nginx.conf
uvicorn serve:app --host 127.0.0.1 --port "$api_port" &
api=$!
nginx -c /tmp/nginx.conf -g 'daemon off;' &
proxy=$!
shutdown() {
    kill -QUIT "$proxy" 2>/dev/null || true
    kill -TERM "$api" 2>/dev/null || true
    wait || true
}
trap 'shutdown; exit 0' TERM INT
wait -n || true
shutdown
exit 1
