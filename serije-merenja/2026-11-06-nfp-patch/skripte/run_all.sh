#!/bin/bash
# Sacuvano kako je pokrenuto: putanje pokazuju na raniji radni folder na serveru autora (~/server-lab/mpc-host-smartnic).
cd ~/server-lab/mpc-host-smartnic/nfp-patch-2026-11-06
sed -i 's/mpstat -P ALL 1 640/mpstat -P ALL 1 660/; s/sampler2.py 640/sampler2.py 660/' run_compare.sh
REPS=3 ./run_compare.sh > run_compare.log 2>&1
echo "compare_rc=$?" >> run_compare.log
./rollback-nfp.sh > rollback.log 2>&1
echo "rollback_rc=$?" >> rollback.log
