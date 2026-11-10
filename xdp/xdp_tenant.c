// SPDX-License-Identifier: GPL-2.0
// Isti program za generic, native i offload rezim: klasifikacija po odredisnom /24,
// brojaci po tenantu i ogranicavanje po tenantu. Koristi samo ono sto NFP offload podrzava:
// hash i array mape, lock xadd na vrednostima mape, bez ktime helpera.
#include <linux/bpf.h>
#include <linux/if_ether.h>
#include <linux/ip.h>
#include <bpf/bpf_helpers.h>
#include <bpf/bpf_endian.h>

#define MAX_TENANTS 8

struct stats {
	__u64 pass_pkts;
	__u64 pass_bytes;
	__u64 drop_pkts;
	__u64 drop_bytes;
};

struct {
	__uint(type, BPF_MAP_TYPE_HASH);
	__uint(max_entries, MAX_TENANTS);
	__type(key, __u32);	/* daddr & /24, mrezni redosled */
	__type(value, __u32);	/* tenant */
} tenant_map SEC(".maps");

struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, MAX_TENANTS);
	__type(key, __u32);
	__type(value, struct stats);
} tenant_stats SEC(".maps");

#ifdef WINDOW_BUDGET
/* Varijanta iz plana: paketi u intervalu i budzet, user space resetuje svake sekunde. */
struct window { __u64 used; __u64 budget; };
struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, MAX_TENANTS);
	__type(key, __u32);
	__type(value, struct window);
} tenant_window SEC(".maps");
#else
/* Verovatnoca odbacivanja po tenantu, 0 = bez ogranicenja, 0xffffffff = sve.
 * User space je racuna iz izmerenog protoka i zadatog limita. */
struct {
	__uint(type, BPF_MAP_TYPE_ARRAY);
	__uint(max_entries, MAX_TENANTS);
	__type(key, __u32);
	__type(value, __u32);
} tenant_policy SEC(".maps");
#endif

SEC("xdp")
int xdp_tenant(struct xdp_md *ctx)
{
	void *data = (void *)(long)ctx->data;
	void *data_end = (void *)(long)ctx->data_end;
	struct ethhdr *eth = data;
	struct iphdr *ip = data + sizeof(*eth);
	struct stats *st;
	__u32 key, *tenant, t;
	__u64 len = data_end - data;

	if ((void *)(ip + 1) > data_end)
		return XDP_PASS;
	if (eth->h_proto != bpf_htons(ETH_P_IP))
		return XDP_PASS;

	key = ip->daddr & bpf_htonl(0xffffff00);
	tenant = bpf_map_lookup_elem(&tenant_map, &key);
	if (!tenant)
		return XDP_PASS;
	t = *tenant;

	st = bpf_map_lookup_elem(&tenant_stats, &t);
	if (!st)
		return XDP_PASS;

#ifdef WINDOW_BUDGET
	{
		struct window *w = bpf_map_lookup_elem(&tenant_window, &t);
		if (w) {
			__sync_fetch_and_add(&w->used, 1);
			if (w->budget && w->used > w->budget)
				goto drop;
		}
	}
#else
	{
		__u32 *p = bpf_map_lookup_elem(&tenant_policy, &t);
		if (p && *p && bpf_get_prandom_u32() < *p)
			goto drop;
	}
#endif
	__sync_fetch_and_add(&st->pass_pkts, 1);
	__sync_fetch_and_add(&st->pass_bytes, len);
	return XDP_PASS;
drop:
	__sync_fetch_and_add(&st->drop_pkts, 1);
	__sync_fetch_and_add(&st->drop_bytes, len);
	return XDP_DROP;
}

char _license[] SEC("license") = "GPL";
