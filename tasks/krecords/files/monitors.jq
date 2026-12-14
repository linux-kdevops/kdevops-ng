# SPDX-License-Identifier: copyleft-next-0.3.1
# What the monitors of a run printed as they stopped, slurped: a line
# of nvme_tp_monitor for each class of command and a line of
# iouring_monitor for each opcode, with the latencies counted in slots
# of powers of two, slot b from 2^b ns. A percentile is the upper edge
# of the slot it falls in, so it is at most twice the latency.
def percentile($slots; $p): ($slots | add) as $all
	| first(foreach range($slots | length) as $slot (0; . + $slots[$slot];
		select(. >= $all * $p) | pow(2; $slot + 1)));
.[]
| if .event_type == "nvme_summary" and .lat_count > 0 then
	"nvme_\(.op_class)" as $name
	| ["\($name)_lat_mean", .lat_sum_ns / .lat_count, "ns", "lower"],
	  ["\($name)_lat_p50", percentile(.lat_log2_ns; 0.5), "ns", "lower"],
	  ["\($name)_lat_p99", percentile(.lat_log2_ns; 0.99), "ns", "lower"]
elif .event_type == "summary" and .completions > 0 then
	"io_uring_\(.op_name | ascii_downcase)" as $name
	| ["\($name)_lat_p50", percentile(.latency_ns_log2; 0.5), "ns", "lower"],
	  ["\($name)_lat_p99", percentile(.latency_ns_log2; 0.99), "ns", "lower"]
elif .event_type == "syscall_summary" and .calls > 0 then
	"syscall_\(.name)" as $name
	| ["\($name)_calls", .calls, "count", "lower"],
	  (if (.errors // 0) > 0 then ["\($name)_errors", .errors, "count", "lower"] else empty end),
	  (if (.req_bytes // 0) > 0 then ["\($name)_req_bytes", .req_bytes, "B", "lower"] else empty end),
	  (if (.ret_bytes // 0) > 0 then ["\($name)_ret_bytes", .ret_bytes, "B", "lower"] else empty end),
	  ["\($name)_lat_mean", .lat_sum_ns / .calls, "ns", "lower"],
	  (if (.lat_log2_ns | add // 0) > 0 then
		["\($name)_lat_p50", percentile(.lat_log2_ns; 0.5), "ns", "lower"],
		["\($name)_lat_p99", percentile(.lat_log2_ns; 0.99), "ns", "lower"]
	   else empty end)
elif .event_type == "syscall_intent" and (.count // 0) > 0 then
	["syscall_\(.syscall)_\(.flag)", .count, "count", "lower"]
else empty end
| @tsv
