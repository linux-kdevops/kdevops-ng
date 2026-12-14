# SPDX-License-Identifier: copyleft-next-0.3.1
# The histograms of what the monitors of a run printed as they stopped,
# slurped, a bucket a line as krecord sample --histograms reads them. A
# line of nvme_tp_monitor is of a class of command and one of
# iouring_monitor of an opcode. Slot b of a latency counts from 2^b ns
# up to 2^(b+1), and slot b of an alignment what 2^b divides and 2^(b+1)
# does not, a bucket of the one value 2^b. The last slot of each has no
# end, which a record writes as 2^53.
#
# A size is a length a request had, a bucket of that one value. A monitor
# keeps a bounded number of lengths, and a class that had more gives its
# sizes by powers of two. The alignment of each length is kept for the
# $most lengths of a class with the most requests.
8 as $most
| def ranges($slots): $slots | to_entries[]
	| [(if .key == 0 then 0 else pow(2; .key) end),
	   (if .key == ($slots | length) - 1 then pow(2; 53) else pow(2; .key + 1) end),
	   .value];
def values($slots): $slots | to_entries[]
	| if .key == ($slots | length) - 1 then [pow(2; .key), pow(2; 53), .value]
	  else [pow(2; .key), "", .value] end;
def name:
	if (.event_type // "") | startswith("nvme") then "nvme_\(.op_class)"
	elif (.event_type // "") | startswith("syscall") then "syscall_\(.name)"
	else "io_uring_\(.op_name // "" | ascii_downcase)" end;
def rows($name; $unit; buckets): buckets | [$name, $unit] + . ;
(map(select((.event_type // "") | endswith("size_alignment"))) | group_by(name)
	| map({key: (.[0] | name), value: .}) | from_entries) as $sizes
| .[]
| name as $name
| if .event_type == "nvme_summary" or .event_type == "syscall_summary" then
	rows("\($name)_latency"; "ns"; ranges(.lat_log2_ns))
elif .event_type == "summary" then
	rows("\($name)_latency"; "ns"; ranges(.latency_ns_log2))
elif (.event_type == "nvme_alignment" or .event_type == "alignment" or .event_type == "syscall_alignment") and .count > 0 then
	rows("\($name)_alignment"; "B"; values(.both_log2)),
	rows("\($name)_start_alignment"; "B"; values(.start_log2)),
	rows("\($name)_length_alignment"; "B"; values(.len_log2)),
	(if .size_overflow > 0 or (has("sizes") | not) then
		rows("\($name)_size"; "B"; ranges(.size_log2 // []))
	else
		rows("\($name)_size"; "B"; ($sizes[$name] // [])[] | [.bytes, "", .count])
	end),
	(($sizes[$name] // []) | sort_by(-.count) | .[:$most][]
	 | rows("\($name)_alignment_of_\(.bytes)"; "B"; values(.both_log2)))
elif .table == "folio_orders" and (.page_bytes // 0) > 0 then
	.page_bytes as $ps
	| rows("pgcache_folio_size"; "B";
		(.orders | to_entries[] | [$ps * pow(2; .key), "", .value]))
else empty end
| select(.[4] > 0) | @tsv
