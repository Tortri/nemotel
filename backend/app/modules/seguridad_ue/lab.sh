#!/usr/bin/env bash
# lab.sh — start, stop and check the ARM 5G lab (OCUDU gNB + srsUE + Open5GS) with one command.
#
#   ./lab.sh start     everything: core, Grafana, routes, gNB, UE, UE default route, Internet NAT
#   ./lab.sh core      only core, Grafana, route and UE namespace (for NEMOTEL's lab control)
#   ./lab.sh stop      stops everything, removes what start added and saves the session's logs
#   ./lab.sh status    shows what is running
#
# Run it as your normal user (not with sudo): it asks for your password once and uses sudo inside.
# gNB and UE run in the background; their output goes to ~/ARM/Logs/gnb_consola.log and ue_consola.log.
# Each session's logs (ue.log, the gNB log if it writes one, both console logs, compressed) and a copy
# of the two config files are saved in ~/ARM/Logs/old/<date_time>/, which NEMOTEL reads for its history.

set -uo pipefail

# --- Paths (change here or set them before running, e.g. CONFIG=... ./lab.sh start) -----------
USER_HOME=$(getent passwd "${SUDO_USER:-${USER:-$(id -un)}}" | cut -d: -f6)
ARM="${ARM:-$USER_HOME/ARM}"
CONFIG="${CONFIG:-$ARM/Config}"
LOGS="${LOGS:-$ARM/Logs}"
OCUDU="${OCUDU:-$USER_HOME/Downloads/ocudu/docker}"
GNB_CFG="${GNB_CFG:-$CONFIG/gnb_zmq.yaml}"
UE_CFG="${UE_CFG:-$CONFIG/ue_zmq.conf}"
CORE=open5gs_5gc
KEEP="${KEEP:-50}"         # saved sessions kept in Logs/old (the oldest are deleted)
RUN=/tmp/armlab            # FIFOs and PIDs that keep gNB/UE stdin open in the background

green() { printf '\033[32m%s\033[0m\n' "$*"; }
red()   { printf '\033[31m%s\033[0m\n' "$*"; }
step()  { printf '\n\033[1m==> %s\033[0m\n' "$*"; }
fail()  { red "ERROR: $*"; exit 1; }

# Wait up to $1 seconds for the command in $2 to succeed
wait_for() {
  local secs=$1 cmd=$2
  for _ in $(seq "$secs"); do
    if eval "$cmd" >/dev/null 2>&1; then return 0; fi
    sleep 1
  done
  return 1
}

# Start a program in the background with its stdin kept open (gNB and srsUE read commands from
# stdin; a background job reading the terminal would be stopped, and /dev/null would give EOF).
# setsid detaches them from this terminal, so they keep running after the script ends.
start_bg() {
  local name=$1 cmd=$2 log=$3
  mkdir -p "$RUN"
  rm -f "$RUN/$name.in"
  mkfifo "$RUN/$name.in"
  setsid sleep infinity > "$RUN/$name.in" &
  echo $! > "$RUN/$name.holder"
  # stdbuf: line-buffered output, so the log fills in real time instead of in big blocks
  sudo setsid bash -c "exec stdbuf -oL -eL $cmd < '$RUN/$name.in' >> '$log' 2>&1" &
}

stop_bg() {
  local name=$1
  if [[ -f "$RUN/$name.holder" ]]; then
    kill "$(cat "$RUN/$name.holder")" 2>/dev/null
    rm -f "$RUN/$name.holder"
  fi
  rm -f "$RUN/$name.in"
}

# Like Ctrl+C; force it after 10 s
stop_proc() {
  local proc=$1
  pgrep -x "$proc" >/dev/null || return 0
  sudo pkill -INT -x "$proc"
  if wait_for 10 "! pgrep -x $proc"; then
    green "$proc stopped"
  else
    sudo pkill -KILL -x "$proc"
    red "$proc did not stop with Ctrl+C: killed"
  fi
}

ue_ip() {
  sudo ip netns exec ue1 ip -4 -o addr show tun_srsue 2>/dev/null | awk '{print $4}' | cut -d/ -f1
}

wan_if() { ip route show default | awk '/default/ {print $5; exit}'; }

# --- saving a session's logs ------------------------------------------------------------------

# srsUE's log: the absolute `filename` in ue_zmq.conf, otherwise Logs/ue.log
ue_log_path() {
  local f
  f=$(grep -E '^[[:space:]]*filename[[:space:]]*=' "$UE_CFG" 2>/dev/null | head -n1 | sed -E 's/^[^=]*=[[:space:]]*//; s/[[:space:]]+$//')
  if [[ "$f" == /* ]]; then echo "$f"; else echo "$LOGS/ue.log"; fi
}

# The gNB's own log: `filename:` inside the `log:` section of gnb_zmq.yaml, if it is an absolute path
gnb_log_path() {
  local f
  f=$(awk '/^log:/ {s=1; next} s && /^[^[:space:]#]/ {s=0} s && /filename:/ {sub(/.*filename:[[:space:]]*/, ""); gsub(/["\047]/, ""); print; exit}' "$GNB_CFG" 2>/dev/null)
  if [[ "$f" == /* ]]; then echo "$f"; fi
}

save_session() {
  local ue_log gnb_log ref="" stamp name dest src dst saved=0
  ue_log=$(ue_log_path)
  gnb_log=$(gnb_log_path)
  for f in "$ue_log" "$LOGS/gnb_consola.log" "$LOGS/ue_consola.log"; do
    if [[ -s "$f" ]]; then ref=$f; break; fi
  done
  [[ -n "$ref" ]] || return 0                       # nothing to save
  stamp=$(stat -c %Y "$ref")
  if [[ "$(cat "$LOGS/.last_saved" 2>/dev/null)" == "$stamp" ]]; then return 0; fi   # already saved

  name=$(date -d "@$stamp" +%F_%H%M%S)              # when the session ended (last write to its log)
  dest="$LOGS/old/$name"
  mkdir -p "$dest"
  for pair in "$ue_log:ue.log" "$gnb_log:gnb.log" "$LOGS/gnb_consola.log:gnb_consola.log" "$LOGS/ue_consola.log:ue_consola.log"; do
    src=${pair%%:*}
    dst=${pair##*:}
    [[ -n "$src" && -s "$src" ]] || continue
    sudo cat "$src" | gzip -c > "$dest/$dst.gz" && saved=$((saved + 1))   # sudo: srsue/gnb run as root
  done
  cp "$UE_CFG" "$GNB_CFG" "$dest/" 2>/dev/null
  echo "$stamp" > "$LOGS/.last_saved"
  : > "$LOGS/gnb_consola.log" 2>/dev/null
  : > "$LOGS/ue_consola.log" 2>/dev/null

  # Keep only the newest $KEEP sessions
  ls -1d "$LOGS"/old/*/ 2>/dev/null | sort | head -n -"$KEEP" | xargs -r rm -rf
  green "Session logs saved: $dest ($saved logs, $(du -sh "$dest" | cut -f1))"
}

# --- start ---------------------------------------------------------------------------------------

start_core() {
  [[ -d "$OCUDU" ]] || fail "OCUDU docker folder not found: $OCUDU (set OCUDU=...)"
  sudo -v || fail "sudo is needed"

  step "Starting the 5G core (Open5GS)"
  (cd "$OCUDU" && sudo docker compose up -d 5gc) || fail "docker compose up 5gc failed"
  wait_for 30 "[[ \$(sudo docker inspect -f '{{.State.Running}}' $CORE) == true ]]" \
    || fail "the core container $CORE is not running"
  # Give the AMF time to open N2 (38412) before the gNB tries to connect
  sleep 10
  green "Core up"

  step "Starting monitoring (Telegraf, InfluxDB, Grafana)"
  (cd "$OCUDU" && sudo docker compose -f docker-compose.ui.yml up -d) || fail "docker compose up (ui) failed"
  wait_for 30 "ip -4 -o addr show | grep -qw 172.19.1.1" \
    && green "Metrics network 172.19.1.1 ready" \
    || fail "the 172.19.1.1 network did not appear (the gNB metrics WebSocket needs it)"

  step "Host route to the UEs and UE namespace"
  sudo ip route replace 10.45.0.0/16 via 10.53.1.2 && green "Route 10.45.0.0/16 via 10.53.1.2"
  ip netns list | grep -qw ue1 || sudo ip netns add ue1
  green "Namespace ue1 ready"
}

start_ran() {
  [[ -f "$GNB_CFG" ]] || fail "gNB config not found: $GNB_CFG"
  [[ -f "$UE_CFG" ]] || fail "UE config not found: $UE_CFG"
  mkdir -p "$LOGS"
  if pgrep -x gnb >/dev/null || pgrep -x srsue >/dev/null; then
    fail "gnb or srsue is already running: run ./lab.sh stop first"
  fi

  save_session   # logs of a previous session that was not stopped with ./lab.sh stop

  step "Starting the gNB"
  local glog="$LOGS/gnb_consola.log"
  : > "$glog"
  start_bg gnb "gnb -c '$GNB_CFG'" "$glog"
  # N2 is up when the gNB has an SCTP association on port 38412 (or it prints "Connected to AMF")
  if wait_for 60 "sudo ss -Sn | grep -q 38412 || grep -q 'Connected to AMF' '$glog'"; then
    green "gNB connected to the AMF (N2 up)"
  else
    red "The gNB did not connect to the AMF in 60 s. gnb running: $(pgrep -x gnb >/dev/null && echo yes || echo no)"
    red "Last lines of $glog:"
    tail -n 15 "$glog"
    exit 1
  fi

  # Telegraf does not reconnect by itself to the gNB WebSocket: restart it now that the gNB is up
  local telegraf
  telegraf=$(sudo docker ps --format '{{.Names}}' | grep -i telegraf | head -n1)
  if [[ -n "$telegraf" ]]; then
    sudo docker restart "$telegraf" >/dev/null && green "Telegraf restarted ($telegraf)"
  fi

  step "Starting the UE"
  local ulog="$LOGS/ue_consola.log"
  : > "$ulog"
  start_bg ue "srsue '$UE_CFG'" "$ulog"
  if wait_for 60 '[[ -n "$(ue_ip)" ]]'; then
    green "UE registered, IP $(ue_ip)"
  else
    red "The UE got no IP in 60 s. Last lines of $ulog:"
    tail -n 15 "$ulog"
    exit 1
  fi

  step "UE default route and Internet access"
  sudo ip netns exec ue1 ip route replace default via 10.45.1.1 dev tun_srsue \
    && green "UE default route via 10.45.1.1"
  sudo sysctl -qw net.ipv4.ip_forward=1
  local wan
  wan=$(wan_if)
  if [[ -n "$wan" ]]; then
    sudo iptables -t nat -C POSTROUTING -o "$wan" -j MASQUERADE 2>/dev/null \
      || sudo iptables -t nat -A POSTROUTING -o "$wan" -j MASQUERADE
    echo "$wan" > "$RUN/nat_if"
    green "NAT on $wan"
  fi

  step "Quick test: UE -> core"
  if sudo ip netns exec ue1 ping -c 2 -W 2 10.53.1.2 >/dev/null; then
    green "Ping UE -> 10.53.1.2 OK"
  else
    red "Ping UE -> 10.53.1.2 failed"
  fi
}

# --- stop ----------------------------------------------------------------------------------------

stop_all() {
  sudo -v || fail "sudo is needed"
  step "Stopping UE and gNB"
  stop_proc srsue
  stop_proc gnb
  stop_bg ue
  stop_bg gnb
  pgrep -f '[i]perf3' >/dev/null && sudo pkill -f '[i]perf3' && green "iperf3 stopped"

  step "Saving the session's logs"
  save_session

  step "Stopping containers"
  if [[ -d "$OCUDU" ]]; then
    (cd "$OCUDU" && sudo docker compose -f docker-compose.ui.yml down) && green "Monitoring stopped"
    (cd "$OCUDU" && sudo docker compose down) && green "Core stopped"
  else
    red "OCUDU folder not found ($OCUDU): containers not stopped"
  fi

  step "Removing routes, namespace and NAT"
  ip netns list | grep -qw ue1 && sudo ip netns del ue1 && green "Namespace ue1 removed"
  sudo ip route del 10.45.0.0/16 2>/dev/null && green "Route 10.45.0.0/16 removed"
  local wan
  wan=$(cat "$RUN/nat_if" 2>/dev/null || wan_if)
  if [[ -n "$wan" ]] && sudo iptables -t nat -C POSTROUTING -o "$wan" -j MASQUERADE 2>/dev/null; then
    sudo iptables -t nat -D POSTROUTING -o "$wan" -j MASQUERADE && green "NAT on $wan removed"
  fi
  rm -rf "$RUN"
  echo
  status
}

# --- status --------------------------------------------------------------------------------------

status() {
  step "Status"
  local ok="\033[32mrunning\033[0m" no="\033[31mstopped\033[0m"
  printf 'gNB:        %b\n' "$(pgrep -x gnb >/dev/null && echo "$ok" || echo "$no")"
  printf 'UE:         %b\n' "$(pgrep -x srsue >/dev/null && echo "$ok" || echo "$no")"
  local ip
  ip=$(ue_ip)
  printf 'UE IP:      %s\n' "${ip:-—}"
  printf 'N2 (SCTP):  %b\n' "$(sudo ss -Sn 2>/dev/null | grep -q 38412 && echo "\033[32mconnected\033[0m" || echo "$no")"
  printf 'Namespace:  %s\n' "$(ip netns list | grep -qw ue1 && echo ue1 || echo —)"
  printf 'Route:      %s\n' "$(ip route show 10.45.0.0/16 | head -n1 || true)"
  echo "Containers:"
  local c
  c=$(sudo docker ps --format '  {{.Names}}  ({{.Status}})')
  echo "${c:-  none}"
}

case "${1:-}" in
  start)  start_core; start_ran; status
          echo; green "Lab up. Grafana: http://127.0.0.1:3300   Logs: $LOGS/gnb_consola.log, $LOGS/ue_consola.log" ;;
  core)   start_core; status
          echo; green "Core and Grafana up, no gNB/UE (start them from NEMOTEL or with ./lab.sh start)." ;;
  stop)   stop_all ;;
  status) status ;;
  *)      echo "Usage: $0 start | core | stop | status"; exit 1 ;;
esac
