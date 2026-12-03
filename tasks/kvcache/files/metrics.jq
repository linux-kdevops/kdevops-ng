# SPDX-License-Identifier: copyleft-next-0.3.1
# kvcache-bench's summary.json, and $peak, the memory.peak of the
# server's cgroup. The server's counters are null where a read of its
# /metrics failed, and a replay that sent no prompt asked the cache
# nothing.
[
	["ttft_p50", .ttft_p50, "s", "lower"],
	["ttft_p95", .ttft_p95, "s", "lower"],
	["ttft_p99", .ttft_p99, "s", "lower"],
	["latency_p50", .latency_p50, "s", "lower"],
	["latency_p95", .latency_p95, "s", "lower"],
	["turns_completed", .turns_completed, "count", "higher"],
	["sessions_failed", .sessions_failed, "count", "lower"],
	["completion_tokens_rate", .completion_tokens / .wall_seconds, "1/s", "higher"],
	["server_memory_peak", ($peak | rtrimstr("\n") | tonumber), "B", "lower"],
	(.cache_metrics_delta // {}
		| select((."vllm:prefix_cache_queries_total" // 0) > 0)
		| ["prefix_cache_hit_ratio",
			."vllm:prefix_cache_hits_total" / ."vllm:prefix_cache_queries_total",
			"", "higher"])
][] | @tsv
