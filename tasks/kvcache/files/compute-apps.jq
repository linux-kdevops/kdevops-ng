# SPDX-License-Identifier: copyleft-next-0.3.1
# A cgroup counts no GPU memory: nvidia-smi prints a PID and its MiB on
# a line, and $procs lists the PIDs of the server's cgroup.
($procs | [scan("[0-9]+")]) as $server
| [split("\n")[] | [scan("[0-9]+")] | select(length == 2 and (.[0] | IN($server[])))
	| .[1] | tonumber]
| select(length > 0)
| ["server_gpu_memory", add * 1048576, "B", "lower"]
| @tsv
