# Prevodi XDP program. xdp_tenant.o se koristi u svim merenjima (verovatnoca odbacivanja po tenantu);
# xdp_tenant_window.o je varijanta sa budzetom po intervalu (-DWINDOW_BUDGET), koju NFP offload odbija.
CLANG ?= clang
CFLAGS = -O2 -g -target bpf -I/usr/include/$(shell uname -m)-linux-gnu

all: xdp_tenant.o xdp_tenant_window.o
xdp_tenant.o: xdp_tenant.c
	$(CLANG) $(CFLAGS) -c $< -o $@
xdp_tenant_window.o: xdp_tenant.c
	$(CLANG) $(CFLAGS) -DWINDOW_BUDGET -c $< -o $@
clean:
	rm -f xdp_tenant.o xdp_tenant_window.o
.PHONY: all clean
