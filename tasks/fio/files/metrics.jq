# SPDX-License-Identifier: copyleft-next-0.3.1
# A job file that starts several jobs sets group_reporting, so jobs[0]
# is all of them. A job that ended in an error measured nothing.
# $before and $after are the device's stat in sysfs around the job
# (Documentation/block/stat.rst): its first two fields count the reads
# the device completed and those merged into another, and its fifth and
# sixth the writes. A job reads or writes, and its metrics are of that.
def counted($field): [$after, $before]
	| map([scan("[0-9]+") | tonumber][$field]) | .[0] - .[1];
# The first line of /proc/stat, the times of every processor together
# (Documentation/filesystems/proc.rst): after "cpu", user, nice, system,
# idle, iowait, irq, softirq, steal, in ticks of $clk_tck a second.
def times: split("\n")[0] | [scan("[0-9]+") | tonumber];
def seconds($fields): [$times_after, $times_before]
	| map(times as $all | [$fields[] | $all[.]] | add)
	| (.[0] - .[1]) / ($clk_tck | rtrimstr("\n") | tonumber);
# /proc/interrupts (irq_seq_show in kernel/irq/proc.c): a column for
# each processor the first line names, then on a row an interrupt's
# number, a count for each column, its chip and, last, who asked for
# it. NVMe names a queue's interrupt nvme0q1, for controller and queue.
def interrupts: split("\n")
	| (.[0] | [scan("CPU[0-9]+")] | length) as $columns
	| [.[1:][] | [scan("[^ ]+")]
		| select(length > $columns + 1)
		| select(.[-1] | test("^\($controller | rtrimstr("\n"))q[0-9]+$"))
		| .[1:$columns + 1][] | tonumber]
	| add;
if .jobs[0].error != 0 then empty else
(if .jobs[0].read.total_ios > 0 then ["read", 0] else ["write", 4] end) as [$way, $field]
| .jobs[0][$way] as $io
| ([$interrupts_after, $interrupts_before] | map(interrupts)) as $raised
| [
	["iops", $io.iops, "1/s", "higher"],
	["bw", $io.bw_bytes, "B/s", "higher"],
	["clat_mean", $io.clat_ns.mean, "ns", "lower"],
	["clat_p99", $io.clat_ns.percentile["99.000000"], "ns", "lower"],
	# A job on a file has no device to count.
	(select($before != "")
		| ["\($way)_ios", counted($field), "count", "lower"],
			["\($way)_merges", counted($field + 1), "count", "higher"]),
	["system_busy", seconds([0, 1, 2, 5, 6]), "s", "lower"],
	["system_softirq", seconds([6]), "s", "lower"],
	# A device that is no NVMe controller has no row of that name.
	(select($raised[0] != null) | ["interrupts", $raised[0] - $raised[1], "count", "lower"])
][] | @tsv
end
