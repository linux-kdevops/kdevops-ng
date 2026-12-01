# SPDX-License-Identifier: copyleft-next-0.3.1
# A job file that starts several jobs sets group_reporting, so jobs[0]
# is all of them. A job that ended in an error measured nothing.
# $before and $after are the device's stat in sysfs around the job
# (Documentation/block/stat.rst): its first two fields count the reads
# the device completed and those merged into another, and its fifth and
# sixth the writes. A job reads or writes, and its metrics are of that.
def counted($field): [$after, $before]
	| map([scan("[0-9]+") | tonumber][$field]) | .[0] - .[1];
if .jobs[0].error != 0 then empty else
(if .jobs[0].read.total_ios > 0 then ["read", 0] else ["write", 4] end) as [$way, $field]
| .jobs[0][$way] as $io
| [
	["iops", $io.iops, "1/s", "higher"],
	["bw", $io.bw_bytes, "B/s", "higher"],
	["clat_mean", $io.clat_ns.mean, "ns", "lower"],
	["clat_p99", $io.clat_ns.percentile["99.000000"], "ns", "lower"],
	["\($way)_ios", counted($field), "count", "lower"],
	["\($way)_merges", counted($field + 1), "count", "higher"]
][] | @tsv
end
