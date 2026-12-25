#!/usr/bin/env bash
# install_cron.sh: the server's schedule, the same three jobs as the PC's Task Scheduler plus the 15-minute paper job
# (added 2026-12-25). Times are the server's own clock, set to America/La_Paz by setup_server.sh.
#     bash ops/server/install_cron.sh --pc-tasks-are-off   install (or refresh) the Tradebot lines in this user's crontab
#     bash ops/server/install_cron.sh --remove  take them out again (everything else in the crontab is kept)
#     bash ops/server/install_cron.sh --show    print the lines without installing
# ONLY ONE COMPUTER MAY RUN THE BOT. Two scans at 20:55 on two machines could each pass live.py's "already ordered"
# checks before either order exists, each would split the whole weather pool, and the loss ledgers would diverge.
# So installing needs --pc-tasks-are-off, typed after these steps (the switch-over, in this order):
#   1. on the PC, turn off the four Tradebot tasks in Task Scheduler (Evening scan, Afternoon settle, Hourly research,
#      Live 15-minute paper) and check none is running;
#   2. copy paper.db, live.db, research data and the off-folder backups from the PC to this server;
#   3. the user puts his own Kalshi key and settings in ~/.kalshi here himself (never Claude);
#   4. then run this script with --pc-tasks-are-off.
# There is no automatic failover between computers while live.py can place orders (CLAUDE.md rule, 2026-12-25).
set -eu
DIR="$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)"
PY="$DIR/.venv/bin/python"
BEGIN="# >>> tradebot (ops/server/install_cron.sh) >>>"
END="# <<< tradebot <<<"
block() {
  cat <<CRON
$BEGIN
# Times are the system clock, which setup_server.sh sets to America/La_Paz and checks (Ubuntu's cron ignores CRON_TZ;
# the line below only documents the zone for the jobs' environment).
CRON_TZ=America/La_Paz
# Evening scan 8:55 PM (jobs.py waits for the network while the 8:50 PM - 1:00 AM window is open), settle 2:51 PM,
# hourly research at :20, PLAN15F 15-minute paper bets at :01/:16/:31/:46. Each job is skipped if the same job is still
# running (flock -n, like Task Scheduler's "do not start a new instance"); jobs.py's own lock keeps different jobs
# from writing paper.db at once. After a reboot the evening job runs once (jobs.py scans only inside the window and
# otherwise only settles), making up a run missed while the server restarted.
55 20 * * * cd "$DIR" && flock -n "$DIR/logs/evening.cron.lock" timeout 6h "$PY" jobs.py evening >/dev/null 2>&1
51 14 * * * cd "$DIR" && flock -n "$DIR/logs/settle.cron.lock" timeout 3h "$PY" jobs.py settle >/dev/null 2>&1
20 * * * * cd "$DIR" && flock -n "$DIR/logs/hourly.cron.lock" timeout 2h "$PY" jobs.py hourly >/dev/null 2>&1
@reboot sleep 120 && cd "$DIR" && flock -n "$DIR/logs/evening.cron.lock" timeout 6h "$PY" jobs.py evening >/dev/null 2>&1
1,16,31,46 * * * * cd "$DIR" && flock -n "$DIR/logs/live15.lock" timeout 14m "$PY" research/live15.py tick >>"$DIR/logs/live15.cron.log" 2>&1
$END
CRON
}
current="$(crontab -l 2>/dev/null || true)"
stripped="$(printf '%s\n' "$current" | awk -v b="$BEGIN" -v e="$END" '$0==b{skip=1} !skip{print} $0==e{skip=0}')"
case "${1:-}" in
  --show) block; exit 0 ;;
  --remove) printf '%s\n' "$stripped" | sed '/^$/N;/^\n$/D' | crontab -; echo "Tradebot lines removed."; exit 0 ;;
  --pc-tasks-are-off) ;;
  *) echo "usage: install_cron.sh --pc-tasks-are-off | --show | --remove   (read the switch-over steps at the top first)"; exit 2 ;;
esac
[ -x "$PY" ] || { echo "no .venv: run ops/server/setup_server.sh first"; exit 1; }
mkdir -p "$DIR/logs"
{ printf '%s\n' "$stripped" | sed '/^$/N;/^\n$/D'; block; } | crontab -
echo "Installed:"; crontab -l | awk -v b="$BEGIN" -v e="$END" '$0==b{p=1} p{print} $0==e{p=0}'
