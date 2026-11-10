# Profil za merenja (6. 11. 2026)

`up.sh` postavlja ovaj profil na `enp5s0np0` pre podizanja kontejnera. Merni profil je izabran 6. 11. 2026.

| Parametar | Vrednost | Pre profila | Zasto |
|---|---|---|---|
| Firmware | `bpf-2.0.6.124` | isto | Omogucava offload; ostaje stalno. `up.sh` ga ne menja |
| RX/TX prstenovi | 4096 / 4096 | 262144 | Podrazumevana vrednost drajvera. Sa 262144 prstenovi drze oko 2,2 GB RAM-a, a native XDP izaziva OOM (5. 11.) |
| RPS | `0000` | `ffff` | Softirq ostaje na jezgru reda. Sa `ffff` obrada ode na CPU izabran hash-om, pa CPU po jezgru ne moze da znaci CPU po tenantu |
| Kanali | 4 combined + 12 TX | isto | 4 RX reda |
| IRQ afinitet | `rxtx-N` na CPU N | isto | Fiksno, `irqbalance` nije instaliran |
| Coalescing | adaptivno iskljuceno; RX i TX 50 µs / 64 okvira | adaptivno ukljuceno, ista osnovna vrednost | Adaptivni rezim menja ponasanje tokom testa. 50 µs / 64 su dosadasnje vrednosti, zadrzane radi uporedivosti; nisu birane merenjem |
| `txqueuelen` kartice | 1000 | 10000 posle pokretanja, 1000 posle reseta drajvera | Podrazumevano, da vrednost ne zavisi od nacina pokretanja. Ne utice na RX test |

## Posle pokretanja servera
Servisi `network-interface-optimization` i `nic-ring-buffer` i `/etc/sysctl.d` nisu menjani jer ih dele i drugi projekti. Pri pokretanju oni ponovo postavljaju prstenove 262144 i RPS `ffff`. **Zato posle svakog pokretanja, a pre merenja, treba pokrenuti `up.sh`.** On ponovo pravi kontejnere.

Sysctl vrednosti (`netdev_budget`, `netdev_max_backlog`, baferi) i governor `schedutil` nisu deo profila i ostaju nasledene.

## Provera
    ethtool -g enp5s0np0
    ethtool -c enp5s0np0
    cat /sys/class/net/enp5s0np0/queues/rx-0/rps_cpus

## Stara merenja
- `run3_default_tuning` je najblize ovom profilu (4096, RPS iskljucen), ali sa adaptivnim coalescing-om.
- Merenja sa prstenovima 262144 i RPS `ffff` (`ctl_A`, `ctl_B`) nisu direktno uporediva sa ovim profilom.
- U ovom profilu jos nista nije izmereno.

Prstenovi su u `xdpctl.sh` i dalje ograniceni: native i generic se odbijaju iznad 32768.
