#!/usr/bin/env bash
# run.sh: the Linux twin of run.bat (added 2026-12-25 for the Oracle Cloud server, the user's choice "Let's use the
# oracle account"). Same commands, same steps, same order, same exit codes; keep the two in step when either changes.
# The scheduled jobs call it through jobs.py and joblock.py (joblock.command maps "run.bat" to this file on Linux).
#   ./run.sh scan | settle | report | dashboard [live] | watch | marks | hourly | structure | discover | freshness |
#            ohlc | micro [minutes] | combo | backup | check | export | test | live ... | learn | attribution |
#            kill [status] | unkill | settings
# Python: $TRADEBOT_PY, else .venv/bin/python next to this file, else python3. Real money stays under live.py's own
# locks (typed unlock, caps, stops, kill switch); nothing here loosens any of them.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
PY="${TRADEBOT_PY:-}"
if [ -z "$PY" ]; then
  if [ -x ".venv/bin/python" ]; then PY=".venv/bin/python"; else PY="$(command -v python3 || true)"; fi
fi
if [ -z "$PY" ] || { ! [ -x "$PY" ] && ! command -v "$PY" >/dev/null 2>&1; }; then
  echo "Python not found (set TRADEBOT_PY or create .venv)"
  exit 1
fi
cmd="$(printf '%s' "${1:-}" | tr '[:upper:]' '[:lower:]')"

scan() {
  local NOLIVE=""
  # kill switch first: when it is on (2), or cannot be checked (anything else), nothing that trades runs; backups,
  # the export and the dashboard still do
  "$PY" -c "import core,sys; f=core.kill_file(); print(('KILL SWITCH ON (%s): scan halted. No paper trades, no shadow orders, no Kalshi orders. Resume: run unkill' % f).encode('ascii','replace').decode('ascii')) if f else None; sys.exit(2 if f else 0)"
  local KS=$?
  if [ "$KS" != "0" ]; then
    [ "$KS" != "2" ] && echo "Could not check the kill switch, so the scan did not run."
    [ -f paper.db ] && "$PY" backup.py manual
    [ -f paper.db ] && "$PY" export.py
    "$PY" dashboard.py --no-open
    "$PY" freshness.py
    [ "$KS" = "2" ] && return 0
    return 1
  fi
  if [ -f paper.db ]; then
    "$PY" backup.py prescan
    local B=$?
    if [ "$B" -ge 4 ]; then echo "Backup failed, so the scan did not run."; return 1
    elif [ "$B" -eq 3 ]; then echo "The live.db backup failed: the paper scan runs, Kalshi orders are skipped this time."; NOLIVE=1
    elif [ "$B" -ge 1 ]; then echo "Backup failed, so the scan did not run."; return 1
    fi
  fi
  if ! "$PY" main.py scan; then
    "$PY" freshness.py
    return 1
  fi
  [ -z "$NOLIVE" ] && "$PY" live.py mirror
  [ -z "$NOLIVE" ] && "$PY" live.py snapshot
  "$PY" shadow.py scan
  "$PY" backup.py postscan
  # PLAN32 (2026-12-23): Polymarket quotes of the same daily-high brackets Kalshi was just quoted (GETs only, places nothing).
  "$PY" research/plan32.py snap
  "$PY" export.py
  "$PY" dashboard.py --no-open
  "$PY" freshness.py
  return 0
}

settle() {
  "$PY" -c "import core; f=core.kill_file(); print(('KILL SWITCH ON (%s): settling only records results (it never trades); scans stay halted until run unkill.' % f).encode('ascii','replace').decode('ascii')) if f else None"
  if ! "$PY" main.py settle; then
    "$PY" freshness.py
    return 1
  fi
  "$PY" live.py sync
  "$PY" live.py snapshot
  "$PY" shadow.py settle
  "$PY" learn.py
  "$PY" attribution.py
  "$PY" research/plan7.py auto
  "$PY" research/plan8.py auto
  "$PY" research/plan9.py auto
  # PLAN25 (2026-12-09): your strategy test, $1 paper bets, read-only on paper.db; places nothing.
  "$PY" research/plan25.py auto
  "$PY" research/plan30.py auto
  # PLAN31 (2026-12-23): Polymarket temperature favorites, paper; reads gamma-api.polymarket.com (GETs only), places nothing.
  "$PY" research/plan31.py auto
  "$PY" research/plan32.py auto
  # PLAN33 (2026-12-24): pure flips of the bot's rain bets under 25c, paper; reads paper.db only, no network, places nothing.
  "$PY" research/plan33.py auto
  # Loss review (2026-12-24): records each losing favorite or flip once; read-only, no network.
  "$PY" research/loss_review.py
  # PLAN35 (2026-12-31): resting-order favorites (reads Kalshi minute candles, places nothing); paper.
  "$PY" research/plan35.py auto
  "$PY" backup.py postsettle
  "$PY" dashboard.py --no-open
  "$PY" freshness.py
  return 0
}

hourly() {
  # Read-only research and prices: nothing here places orders, so it runs even while the kill switch is on.
  "$PY" research/plan4_launch.py
  "$PY" research/structure.py scan --every 21600
  "$PY" research/discover.py refresh --every 21600 --singles
  "$PY" research/ohlc_audit.py run --every 86400
  # PLAN31: Polymarket temperature quotes 6 h to 1 h before each city's day (GETs only, places nothing).
  "$PY" research/plan31.py snap
  "$PY" marks.py
  "$PY" freshness.py --clock
  # Kalshi's own account figures for the dashboard (read-only: places nothing, writes no ledger).
  "$PY" live.py snapshot
  "$PY" dashboard.py --no-open
  return 0
}

case "$cmd" in
  scan) scan; exit $? ;;
  settle) settle; exit $? ;;
  report)
    "$PY" main.py report
    "$PY" shadow.py report
    "$PY" dashboard.py --no-open
    exit 0 ;;
  dashboard)
    "$PY" marks.py
    if [ "$(printf '%s' "${2:-}" | tr '[:upper:]' '[:lower:]')" = "live" ]; then
      # Read-only: dashboard_server.py runs only "live.py snapshot" (Kalshi GETs, live.db read-only) and rebuilds the page.
      "$PY" dashboard_server.py; exit $?
    fi
    "$PY" dashboard.py ${2:+"$2"}
    exit 0 ;;
  marks)
    "$PY" marks.py
    "$PY" dashboard.py --no-open
    exit 0 ;;
  hourly) hourly; exit $? ;;
  structure)
    "$PY" research/structure.py scan
    "$PY" dashboard.py --no-open
    exit 0 ;;
  discover)
    "$PY" research/discover.py refresh
    "$PY" research/discover.py summary
    exit 0 ;;
  freshness) "$PY" freshness.py ${2:+"$2"} ${3:+"$3"}; exit $? ;;
  ohlc) "$PY" research/ohlc_audit.py run; exit 0 ;;
  micro)
    # Read-only polling, about 5 requests a second; nothing is traded.
    MINS="${2:-30}"
    "$PY" research/micro.py record --minutes "$MINS" || exit 1
    "$PY" research/micro.py analyze
    exit 0 ;;
  combo)
    "$PY" research/combo.py settle
    "$PY" research/combo.py snapshot
    "$PY" research/combo.py report
    exit 0 ;;
  watch)
    # Read-only: marks.py only reads Kalshi prices; nothing here places orders.
    echo "Live dashboard: prices of open paper trades and the page refresh every 5 minutes. Ctrl+C to stop."
    "$PY" marks.py
    "$PY" dashboard.py --live
    while "$PY" -c "import time; time.sleep(300)"; do
      "$PY" marks.py
      "$PY" dashboard.py --no-open --live
    done
    exit 1 ;;
  backup) "$PY" backup.py manual; exit $? ;;
  check) "$PY" check.py; exit $? ;;
  export) "$PY" export.py; exit $? ;;
  test) "$PY" tests/run_all.py; exit $? ;;
  live) "$PY" live.py ${2:+"$2"} ${3:+"$3"} ${4:+"$4"}; exit $? ;;
  settings) "$PY" settings.py; exit $? ;;
  learn) "$PY" learn.py ${2:+"$2"}; exit $? ;;
  attribution) "$PY" attribution.py; exit $? ;;
  kill)
    sub="$(printf '%s' "${2:-}" | tr '[:upper:]' '[:lower:]')"
    if [ "$sub" = "status" ]; then "$PY" killswitch.py status; exit $?; fi
    if [ "$sub" = "off" ]; then echo "To turn the kill switch off, type ./run.sh unkill yourself in a terminal."; exit 1; fi
    "$PY" killswitch.py on; RC=$?
    "$PY" dashboard.py --no-open
    exit $RC ;;
  unkill)
    "$PY" killswitch.py off; RC=$?
    "$PY" dashboard.py --no-open
    exit $RC ;;
  *)
    echo "Usage: ./run.sh scan | settle | report | dashboard [live] | watch | marks | hourly | structure | discover | freshness | ohlc | micro | combo | backup | check | export | test | live | learn | attribution | kill | unkill | settings"
    exit 1 ;;
esac
