#!/bin/bash
# Brise servise, OvS kontejnere i br-tier0. Kartica ostaje podignuta, firmware i drajver se ne diraju.
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"
sudo -n bash "$D/3 - Start Lab/delete.sh" -y
