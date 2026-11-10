#!/bin/bash
# Serija merenja merenje-2 (ranije iteracija 1b, 8. 11. 2026): ponavljanje merenja-1 sa sampler4.py (frekvencija i C-stanja jezgara).
# Ista matrica, brzine, trajanje koraka i profil kao merenje-1 (run_merenje-1.sh); razlike: 3 ponavljanja, seme 2000+r,
# sampler4.py, analyze_point4.py, putanje relativno od korena ovog foldera. Parametri: serije-merenja/merenje-2/PARAMETRI.md
# Pokretati u tmux-u: tmux new -d -s merenje2 ./run_merenje-2.sh
# Nastavlja gde je stalo: tacka sa DONE se preskace, nedovrsena se ponavlja.
# Na kraju i posle svake greske: XDP odvojen, originalni nfp (rollback-nfp.sh), up.sh, verify.sh. Firmware se ne dira.
set -u
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D"
N="$(cd "$D/../.." && pwd)"; XC=$N/xdp/xdpctl.sh; AN=$N/scripts/analiza/analyze_point4.py
PKO=$N/nfp-patch/build/nfp.ko; RB=$N/nfp-patch/rollback-nfp.sh; DEV=enp5s0np0; FW=bpf-2.0.6.124
OUT=${OUT:-$N/data/raw/merenje-2}; RES=$OUT/rezultati.csv
REPS=${REPS:-3}; SETTLE=25; DUR=60; RAM_MIN_KB=1048576
ORIG_SV=$(modinfo -F srcversion nfp); PATCH_SV=$(modinfo -F srcversion "$PKO")
mkdir -p "$OUT"; LOG=$OUT/campaign.log; SPID=""; WD=""
log() { echo "$(date -u +%F' '%H:%M:%S) $*" | tee -a "$LOG"; }
loaded() { cat /sys/module/nfp/srcversion 2>/dev/null; }
die() { log "GRESKA: $*"; echo "$(date -u +%H:%M:%S) $*" >> "$OUT/run_errors.txt"; exit 1; }
stop_sampler() { [ -n "$SPID" ] || return 0; touch "$P/STOP"; wait $SPID 2>/dev/null; rm -f "$P/STOP"; SPID=""; }
profile_ok() { # merni profil + firmware; ispisuje razlog ako nije
  local rx c rps q fw
  fw=$(ethtool -i $DEV | awk -F': ' '/firmware-version/{print $2}'); case "$fw" in *$FW*) ;; *) echo "firmware '$fw'"; return 1;; esac
  rx=$(ethtool -g $DEV | sed -n '/Current/,$p' | awk '/^RX:/{print $2; exit}'); [ "$rx" = 4096 ] || { echo "RX prsten $rx"; return 1; }
  c=$(ethtool -c $DEV | grep -E '^(rx|tx)-(usecs|frames):' | awk '{print $2}' | tr '\n' ' '); [ "$c" = "50 64 50 64 " ] || { echo "coalescing $c"; return 1; }
  ethtool -c $DEV | grep -q 'Adaptive RX: off  TX: off' || { echo "adaptivni coalescing"; return 1; }
  rps=$(cat /sys/class/net/$DEV/queues/rx-*/rps_cpus | sort -u | tr -d '0\n,'); [ -z "$rps" ] || { echo "RPS $rps"; return 1; }
  q=$(cat /sys/class/net/$DEV/tx_queue_len); [ "$q" = 1000 ] || { echo "txqueuelen $q"; return 1; }
}
state() { { echo "### $1 $(date -u)"; ethtool -i $DEV | grep firmware; echo "nfp $(loaded)"; ethtool -g $DEV | sed -n '/Current/,$p' | grep -E '^RX:'; cat /sys/class/net/$DEV/queues/rx-0/rps_cpus; free -m | sed -n 2p; sudo -n bpftool net show dev $DEV | sed -n 2p; } >> "$OUT/state_log.txt" 2>&1; }
infra_up() { # posle svake promene drajvera
  "$N/infra/up.sh" >> "$OUT/up.log" 2>&1 || die "up.sh rc!=0 ($1)"; sleep 12
  timeout 90 "$N/infra/verify.sh" > "$OUT/verify_last.txt" 2>&1; cat "$OUT/verify_last.txt" >> "$OUT/verify.log"
  grep -q 'svi tenanti odgovaraju' "$OUT/verify_last.txt" || die "verify.sh nije OK ($1)"
  local why; why=$(profile_ok) || die "profil nije ispravan posle $1: $why"
  state "posle_$1"
}
restore_orig() {
  log "vracam originalni nfp (rollback-nfp.sh)"
  bash "$RB" >> "$OUT/rollback.log" 2>&1; echo "rollback_rc=$?" >> "$OUT/rollback.log"
  [ "$(loaded)" = "$ORIG_SV" ] || { log "ROLLBACK: ucitan $(loaded), ocekivan $ORIG_SV"; return 1; }
  timeout 90 "$N/infra/verify.sh" > "$OUT/verify_last.txt" 2>&1; cat "$OUT/verify_last.txt" >> "$OUT/verify.log"
  grep -q 'svi tenanti odgovaraju' "$OUT/verify_last.txt" || { log "ROLLBACK: verify nije OK"; return 1; }
  local why; why=$(profile_ok) || { log "ROLLBACK: profil: $why"; return 1; }
  state "original"; log "original ucitan, verify OK, $(ethtool -i $DEV | grep firmware)"
}
load_patched() {
  log "ucitavam izmenjen nfp ($PATCH_SV) za blok C"
  $XC detach
  sudo -n modprobe -r nfp || die "modprobe -r nfp"
  sudo -n modprobe tls; sudo -n insmod "$PKO" || { sudo -n modprobe nfp; die "insmod izmenjenog modula"; }
  for _ in $(seq 60); do ethtool -i $DEV >/dev/null 2>&1 && break; sleep 1; done
  [ "$(loaded)" = "$PATCH_SV" ] || die "izmenjen modul nije ucitan ($(loaded))"
  infra_up patched
}
need_driver() { # $1 = orig|patched
  if [ "$1" = patched ]; then [ "$(loaded)" = "$PATCH_SV" ] || load_patched
  else [ "$(loaded)" = "$ORIG_SV" ] || { restore_orig || die "povratak originalnog drajvera"; }; fi
}
finish() {
  local rc=$?; trap - EXIT INT TERM HUP
  [ -n "$WD" ] && kill $WD 2>/dev/null
  stop_sampler; $XC detach 2>/dev/null
  if [ "$(loaded)" != "$ORIG_SV" ]; then restore_orig || log "PAZNJA: povratak originalnog drajvera nije potvrdjen"; fi
  log "kraj (rc=$rc): ucitan $(loaded), original $ORIG_SV, $(ethtool -i $DEV | grep firmware), gotovo $(ls "$OUT"/*/DONE 2>/dev/null | wc -l) tacaka"
}
trap finish EXIT; trap 'log "prekid signalom"; exit 1' INT TERM HUP; trap 'die "ERR na liniji $LINENO"' ERR
plan() { # redosled za ponavljanje $1: tacke bez C izmesane, blok C (izmesan) na slucajnom mestu
  python3 - "$1" <<'EOF'
import random, sys
r = int(sys.argv[1]); g = random.Random(2000 + r)
nc = [('none', 'na', s) for s in (1518, 64)] + [(c, d, s) for c in 'AB' for d in (0, 25, 50, 90, 100) for s in (1518, 64)]
cb = [('C', d, s) for d in (0, 25, 50, 90, 100) for s in (1518, 64)]
g.shuffle(nc); g.shuffle(cb); k = g.randint(0, len(nc))
for c, d, s in nc[:k] + cb + nc[k:]: print(f'r{r}_{c}_{d}_{s} {c} {d} {s}')
EOF
}
point() { local id=$1 cfg=$2 drop=$3 size=$4 rep=${1%%_*} mode step mbps n
  P=$OUT/$id; [ -e "$P/DONE" ] && return 0
  case $cfg in none) mode=none;; A) mode=generic;; B) mode=native;; C) mode=offload;; esac
  case $size in 1518) mbps=1666.7; step=3t_5g_1518;; 64) mbps=85.33; step=3t_64b_500k;; esac
  [ "$cfg" = C ] && need_driver patched || need_driver orig
  [ -e "$OUT/ABORT_RAM" ] && die "RAM ispod granice"
  local why; why=$(profile_ok) || die "profil pre $id: $why"
  rm -rf "$P"; mkdir -p "$P"; log "tacka $id ($mode, drop $drop %, $size B, $mbps Mb/s po tenantu)"
  : > "$P/fast_1hz.csv"; : > "$P/nfp_1hz.csv"; echo "step,event,t_epoch,mbps,frame,tenants" > "$P/events.csv"
  : > "$P/trex_results.jsonl"; : > "$P/ethtool_snapshots.txt"; : > "$P/trex.err"; : > "$P/xdp_stats.txt"
  $XC detach
  sudo -n python3 "$D/sampler4.py" "$P/STOP" "$P/fast_1hz.csv" "$P/nfp_1hz.csv" & SPID=$!
  if [ "$mode" != none ]; then
    $XC attach $mode > "$P/attach.txt" 2>&1 || die "ATTACH_FAIL $id"
    for t in 1 2 3; do $XC policy $t $drop || die "policy $id"; done
  fi
  state "$id"; sleep $SETTLE
  { echo "### $step start $(date +%s.%N)"; [ "$mode" != none ] && $XC stats; } >> "$P/xdp_stats.txt" 2>&1
  RAW=$P "$D/run_step.sh" $step $mbps $DUR $size "1 2 3"
  { echo "### $step end $(date +%s.%N)"; [ "$mode" != none ] && $XC stats; } >> "$P/xdp_stats.txt" 2>&1
  $XC detach; stop_sampler
  n=$(grep -c "\"step\":\"$step\"" "$P/trex_results.jsonl")
  [ "$n" -ge 3 ] || die "TREX_FAIL $id: $n/3 rezultata ($(tail -2 "$P/trex.err" | tr '\n' ' '))"
  [ -s "$RES" ] || python3 "$AN" "$P" x 0 0 --header > "$RES"
  python3 "$AN" "$P" "${rep}_$cfg" "$drop" "$size" >> "$RES" 2>>"$P/analyze.err" || die "analiza $id"
  log "  $(tail -1 "$RES")"
  touch "$P/DONE"
}
# --- start
( while sleep 5; do m=$(awk '/MemAvailable/{print $2}' /proc/meminfo); if [ "$m" -lt $RAM_MIN_KB ]; then echo "$(date -u +%H:%M:%S) RAM $m kB" >> "$OUT/ABORT_RAM"; $XC detach; kill -TERM $$; exit 0; fi; done ) & WD=$!
log "start, REPS=$REPS, original $ORIG_SV, izmenjen $PATCH_SV, ucitan $(loaded), koren $N"
[ "$(loaded)" = "$ORIG_SV" ] || [ "$(loaded)" = "$PATCH_SV" ] || die "nepoznat nfp modul $(loaded)"
[ "$ORIG_SV" != "$PATCH_SV" ] || die "izmenjen i originalni modul imaju isti srcversion"
for r in $(seq 1 $REPS); do
  plan $r > "$OUT/redosled_r$r.txt"
  while read -r id cfg drop size; do point $id $cfg $drop $size; done < <(cat "$OUT/redosled_r$r.txt")
done
need_driver orig
log "merenje-2 zavrseno"
