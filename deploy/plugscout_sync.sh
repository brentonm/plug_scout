#!/bin/bash
# Run by cron on the web host, for example every 15 minutes:
#   */15 * * * * /bin/bash $HOME/plug_camper/deploy/plugscout_sync.sh
# Pulls origin main, and when it moved (or the site folder is missing) rebuilds the
# static Plug Scout site and swaps it into the web folder. Needs git and python3 only.
# Output goes to ~/plugscout-logs/sync.log.
#
# Settings (environment variables, all optional):
#   PLUGSCOUT_REPO     clone of this repository       default $HOME/plug_camper
#   PLUGSCOUT_WEBROOT  folder the site is served from default $HOME/apps.brentonm.com/plugscout
#   PLUGSCOUT_PYTHON   python to build with           default python3
#   PLUGSCOUT_LOGDIR   where the log and last deploy are kept  default $HOME/plugscout-logs
REPO=${PLUGSCOUT_REPO:-$HOME/plug_camper}
WEBROOT=${PLUGSCOUT_WEBROOT:-$HOME/apps.brentonm.com/plugscout}
PY=${PLUGSCOUT_PYTHON:-python3}
LOGDIR=${PLUGSCOUT_LOGDIR:-$HOME/plugscout-logs}
mkdir -p "$LOGDIR"
LOG=$LOGDIR/sync.log
if [ -f "$LOG" ] && [ "$(stat -c %s "$LOG")" -gt 1048576 ]; then : > "$LOG"; fi
{
  echo "== $(date -u +%FT%TZ)"
  cd "$REPO" || exit 1
  git pull --ff-only -q origin main || { echo "pull failed"; exit 1; }
  SHA=$(git rev-parse HEAD)
  if [ -f "$LOGDIR/last-sha" ] && [ "$(cat "$LOGDIR/last-sha")" = "$SHA" ] && [ -f "$WEBROOT/index.html" ]; then
    echo "up to date at $SHA"
    exit 0
  fi
  NEW="$WEBROOT.new"
  OLD="$WEBROOT.old"
  rm -rf "$NEW" "$OLD"
  "$PY" scripts/build_bundle.py "$NEW" || { echo "build failed"; rm -rf "$NEW"; exit 1; }
  [ -f "$NEW/index.html" ] || { echo "build produced no index.html"; rm -rf "$NEW"; exit 1; }
  [ -d "$WEBROOT" ] && mv "$WEBROOT" "$OLD"
  mv "$NEW" "$WEBROOT" || { echo "swap failed"; [ -d "$OLD" ] && mv "$OLD" "$WEBROOT"; exit 1; }
  rm -rf "$OLD"
  echo "$SHA" > "$LOGDIR/last-sha"
  echo "deployed $SHA to $WEBROOT"
} >> "$LOG" 2>&1
