#!/usr/bin/env bash
# Copy arm/ (and the sim page and USB bridges from ../sim) to armster and (re)start the layout editor service there.
#
#   ./deploy.sh                    then open http://armster:8792 (over Tailscale)
#
# Installs deploy/homeostat-editor.service into /etc/systemd/system, enabled at boot.
# Plans made on the Pi stay on the Pi, in ~/homeostat-arm/arm/plans.
set -euo pipefail
HOST=${ARM_HOST:-pi@armster}
cd "$(dirname "$0")"

# Restarting the service ends whatever it is doing: a plan, or an air-run with the arm moving.
if [ "${FORCE:-}" != "1" ] && ssh "$HOST" 'curl -s -m 5 http://$(tailscale ip -4):8792/api/job' 2>/dev/null | grep -q '"state": "running"'; then
  echo "The editor is busy (a plan or an air-run is running). Try again when it's done, or FORCE=1 ./deploy.sh." >&2
  exit 1
fi

ssh "$HOST" 'mkdir -p ~/homeostat-arm/arm/plans'
# which version this is (armster has no git): shown on the pages, stored in plans, printed in run logs
printf '{"commit": "%s", "date": "%s", "changes": %d, "deployed": "%s"}
'   "$(git rev-parse --short HEAD)" "$(git log -1 --format=%cI)" "$(git status --porcelain arm deploy.sh ../sim | wc -l)"   "$(date -Iseconds)" > arm/VERSION
echo "deploying $(cat arm/VERSION)"
# armster keeps its old flat layout: the sim files land next to editor.py, which looks there first
scp -q arm/VERSION arm/*.py arm/editor.html arm/viewer_template.html ../sim/node.py ../sim/fader.py ../sim/volkshomeostat.html ../sim/fader.html "$HOST:homeostat-arm/arm/"
scp -q deploy/homeostat-editor.service "$HOST:/tmp/homeostat-editor.service"
ssh "$HOST" 'sudo install -m 644 /tmp/homeostat-editor.service /etc/systemd/system/homeostat-editor.service \
  && rm /tmp/homeostat-editor.service \
  && sudo systemctl daemon-reload \
  && sudo systemctl enable --quiet homeostat-editor \
  && sudo systemctl restart homeostat-editor \
  && sleep 3 \
  && systemctl is-active homeostat-editor \
  && journalctl -u homeostat-editor -n 3 --no-pager -o cat'
