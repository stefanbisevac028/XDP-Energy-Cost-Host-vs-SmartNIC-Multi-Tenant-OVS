#!/bin/bash
# Podize mpc-host-smartnic infrastrukturu: enp5s0np0 -> br-tier0 -> veth -> ovs-N -> svcN (10.10.N.101).
# Brise i ponovo pravi kontejnere ovs-tier0, ovs-1..3 i svc1..3 (ista imena).
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
# Merni profil kartice (PROFILE.md). Posle pokretanja sistema servisi vracaju druge vrednosti, pa se up.sh pokrece pre merenja.
source "$D/../firmware/fw-common.sh"
apply_tuning
sudo -n bash "$D/2 - Setup Lab/setup.sh"
sudo -n bash "$D/3 - Start Lab/start.sh"
