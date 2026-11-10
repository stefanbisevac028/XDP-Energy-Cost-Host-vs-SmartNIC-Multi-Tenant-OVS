# mpc-host-smartnic infrastruktura

Ista topologija kao ranije (`enp5s0np0` -> `br-tier0` -> veth -> `ovs-N` -> `svcN`), ali svaki tenant ima svoj opseg.

| Tenant | Opseg | Servis | MAC servisa | TRex |
|---|---|---|---|---|
| 1 | 10.10.1.0/24 | 10.10.1.101 | 02:00:0a:0a:01:65 | trex1, 10.10.1.11 |
| 2 | 10.10.2.0/24 | 10.10.2.101 | 02:00:0a:0a:02:65 | trex2, 10.10.2.11 |
| 3 | 10.10.3.0/24 | 10.10.3.101 | 02:00:0a:0a:03:65 | trex3, 10.10.3.11 |

- `./up.sh`: podize OvS kontejnere i servise.
- `./down.sh`: brise ih, zajedno sa `br-tier0`.
- `./verify.sh`: ping i kratak iperf3 sa servera, preko privremenog netns-a.
- `./tg-apply-ips.sh`: postavlja nove IP adrese na generatoru (ponovo pravi TRex kontejnere).

Kontejneri koriste image `server-lab/ovs:latest` (OvS sa agentom `/agent.sh`) i `nicolaka/netshoot:latest`; image `server-lab/ovs` nije deo ovog repoa.

Agenti u kontejnerima citaju `2 - Setup Lab/flows.txt` iz ovog foldera.

Opsezi su razlicite IP mreze, ali svi tenanti i dalje dele isti L2 domen na `br-tier0`.

