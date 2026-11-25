# SPDX-License-Identifier: copyleft-next-0.3.1
# A job file that starts several jobs sets group_reporting, so jobs[0]
# is all of them. A job that ended in an error measured nothing.
# $before and $after are the device's stat in sysfs around the job
# (Documentation/block/stat.rst): its fifth field counts the writes the
# device completed, and its sixth the writes merged into another.
def counted($field): [$after, $before]
	| map([scan("[0-9]+") | tonumber][$field]) | .[0] - .[1];
if .jobs[0].error != 0 then empty else
.jobs[0].write as $write
| [
	["iops", $write.iops, "1/s", "higher"],
	["bw", $write.bw_bytes, "B/s", "higher"],
	["clat_mean", $write.clat_ns.mean, "ns", "lower"],
	["clat_p99", $write.clat_ns.percentile["99.000000"], "ns", "lower"],
	["write_ios", counted(4), "count", "lower"],
	["write_merges", counted(5), "count", "higher"]
][] | @tsv
end
