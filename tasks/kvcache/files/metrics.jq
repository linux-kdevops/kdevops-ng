# SPDX-License-Identifier: copyleft-next-0.3.1
# kvcache-bench's summary.json. The servers' counters are null where a
# read of their /metrics failed, and a metric of a counter that did not
# move is left out: a replay that sent no prompt asked the cache nothing.
def mean($delta; $name; $as):
	$delta | select((.[$name + "_count"] // 0) > 0)
	| [$as, .[$name + "_sum"] / .[$name + "_count"], "s", "lower"];
# LMCache names a counter with its unit, which a release may change.
def counted($delta; $prefix):
	[$delta | to_entries[] | select(.key | startswith($prefix)) | .value] | add // 0;
(.cache_metrics_delta // {}) as $vllm
| (.cache_server_metrics_delta // {}) as $lmcache
| [
	["ttft_p50", .ttft_p50, "s", "lower"],
	["ttft_p95", .ttft_p95, "s", "lower"],
	["ttft_p99", .ttft_p99, "s", "lower"],
	["latency_p50", .latency_p50, "s", "lower"],
	["latency_p95", .latency_p95, "s", "lower"],
	["turns_completed", .turns_completed, "count", "higher"],
	["sessions_failed", .sessions_failed, "count", "lower"],
	["completion_tokens_rate", .completion_tokens / .wall_seconds, "1/s", "higher"],
	($vllm | select((."vllm:prefix_cache_queries_total" // 0) > 0)
		| ["prefix_cache_hit_ratio",
			."vllm:prefix_cache_hits_total" / ."vllm:prefix_cache_queries_total",
			"", "higher"]),
	mean($vllm; "vllm:request_queue_time_seconds"; "server_queue_mean"),
	mean($vllm; "vllm:request_prefill_time_seconds"; "server_prefill_mean"),
	mean($vllm; "vllm:request_decode_time_seconds"; "server_decode_mean"),
	mean($vllm; "vllm:time_to_first_token_seconds"; "server_ttft_mean"),
	(counted($lmcache; "lmcache_mp_lookup_requested") as $asked
		| select($asked > 0)
		| ["lmcache_hit_ratio", counted($lmcache; "lmcache_mp_lookup_hit") / $asked,
			"", "higher"]),
	(("l1_evicted", "l2_store_completed", "l2_load_completed") as $name
		| counted($lmcache; "lmcache_mp_" + $name + "_total") as $count
		| select($count > 0)
		| ["lmcache_" + $name, $count, "count", "lower"])
][] | @tsv
