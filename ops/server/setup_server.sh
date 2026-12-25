#!/usr/bin/env bash
# setup_server.sh: one-time setup of the Oracle Cloud server for the tradebot (added 2026-12-25, the user's choice
# "Let's use the oracle account"). Run it as the server's normal user (ubuntu) from the tradebot folder:
#     bash ops/server/setup_server.sh
# What it does, and nothing more (package list: python3-venv and cron; pip: requirements-server.txt, the PC's
# pinned versions of requests and cryptography and their own dependencies):
#   1. installs python3-venv and cron (Ubuntu's packages) with apt;
#   2. sets the server's clock zone to America/La_Paz (UTC-4), so 8:55 PM, the scan window and every log line mean
#      the same as on the PC;
#   3. creates .venv in the tradebot folder and installs requirements-server.txt into it;
#   4. creates logs/ and the off-folder backup folder ~/Documents/tradebot_backups.
# It does NOT schedule anything (ops/server/install_cron.sh does that, at the switch-over), never touches ~/.kalshi
# (the user puts his own Kalshi key there himself), and opens no network port.
set -eu
cd "$(dirname "$(readlink -f "$0")")/../.."
[ -f main.py ] && [ -f live.py ] || { echo "run this from the tradebot folder"; exit 1; }
echo "== 1/4 python3-venv and cron"
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-venv cron
echo "== 2/4 time zone America/La_Paz"
sudo timedatectl set-timezone America/La_Paz
sudo systemctl enable --now cron
sudo systemctl restart cron          # cron reads the zone when it starts: restart it so 20:55 means La Paz time
[ "$(date +%z)" = "-0400" ] || { echo "the clock zone is not UTC-4 ($(date +%Z %z)); stopping"; exit 1; }
timedatectl | grep -i "time zone"
echo "== 3/4 .venv with requirements.txt"
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements-server.txt
.venv/bin/python -c "import requests, cryptography, zoneinfo, sqlite3; print('python ok:', __import__('sys').version.split()[0])"
echo "== 4/4 folders"
mkdir -p logs "$HOME/Documents/tradebot_backups"
chmod +x run.sh ops/server/*.sh
echo "Setup done. Nothing is scheduled yet: ops/server/install_cron.sh does that at the switch-over."
