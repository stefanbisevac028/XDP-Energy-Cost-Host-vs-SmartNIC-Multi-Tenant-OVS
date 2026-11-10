#!/bin/bash
# Na generatoru menja samo IP adrese: trexN -> 10.10.N.11, odrediste 10.10.N.101. TRex cita IP iz env-a pri
# kreiranju kontejnera, pa je potrebno ponovno kreiranje; rucno ubacene trex_bw.py i trex_udp.py se vracaju.
set -euo pipefail
KEY="${KEY:-$HOME/.ssh/id_ed25519_nsovs}"; TG="${TG:-stefan@192.168.0.61}"
ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=10 "$TG" 'bash -s' <<'TG'
set -e
cd ~/traffic-generator
B=mpc-host-smartnic/backup-ip-2026-11-04
if [ ! -e "$B/lab.env" ]; then
  mkdir -p "$B"; cp lab.env "$B/lab.env"
  for c in trex1 trex2 trex3; do docker exec $c cat /etc/trex_cfg.yaml > "$B/trex_cfg-$c.yaml"; done
fi
sed -i -E 's/^TREX_IPS=\(.*\)$/TREX_IPS=("10.10.1.11" "10.10.2.11" "10.10.3.11")/; s/^TREX_DEST_IPS=\([^)]*\)/TREX_DEST_IPS=("10.10.1.101" "10.10.2.101" "10.10.3.101")/' lab.env
diff "$B/lab.env" lab.env || true
sudo -n bash "3 - Start Lab/start.sh" | sed -n '/TRex lab/,/^$/p'
for c in trex1 trex2 trex3; do for f in trex_bw.py trex_udp.py; do docker cp "3 - Start Lab/$f" "$c:/opt/trex/$f"; done; done
for c in trex1 trex2 trex3; do docker exec $c sed -n '/port_info/,/default_gw/p' /etc/trex_cfg.yaml | grep -E 'ip:|default_gw' | tr -s ' ' | tr '\n' ' '; echo; done
sudo -n bash "3 - Start Lab/ping.sh"
TG
