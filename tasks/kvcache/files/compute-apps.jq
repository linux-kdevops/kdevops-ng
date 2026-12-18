# SPDX-License-Identifier: copyleft-next-0.3.1
# A cgroup counts no GPU memory: nvidia-smi prints a PID and its MiB on
# a line, and $procs lists the PIDs of the server's cgroup.
($procs | [scan("[0-9]+")]) as $server
| def gpu_mib:
	[split("\n")[] | [scan("[0-9]+")]
		| select(length == 2 and (.[0] | IN($server[])))
		| .[1] | tonumber]
	| if length > 0 then add else 0 end;
(($ARGS.named.before // "") | gpu_mib) as $b | gpu_mib as $a
| if $b > 0 and $a > 0 then
	["server_gpu_memory_before", $b * 1048576, "B", "lower"],
	["server_gpu_memory_after", $a * 1048576, "B", "lower"],
	if $a != $b then
		["server_gpu_memory_delta", ($a - $b) * 1048576, "B", "lower"]
	else empty end
elif $a > 0 then
	["server_gpu_memory", $a * 1048576, "B", "lower"]
else empty end
| @tsv
