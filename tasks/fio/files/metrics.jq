# SPDX-License-Identifier: copyleft-next-0.3.1
# A job file that starts several jobs sets group_reporting, so jobs[0]
# is all of them. A job that ended in an error measured nothing.
if .jobs[0].error != 0 then empty else
.jobs[0].write as $write
| (.disk_util | map(select(.name == $device))[0]
	| if . == null then error("disk_util has no " + $device) else . end) as $disk
| [
	["iops", $write.iops, "1/s", "higher"],
	["bw", $write.bw_bytes, "B/s", "higher"],
	["clat_mean", $write.clat_ns.mean, "ns", "lower"],
	["clat_p99", $write.clat_ns.percentile["99.000000"], "ns", "lower"],
	["write_ios", $disk.write_ios, "count", "lower"],
	["write_merges", $disk.write_merges, "count", "higher"]
][] | @tsv
end
