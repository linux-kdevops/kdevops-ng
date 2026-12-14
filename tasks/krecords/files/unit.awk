# SPDX-License-Identifier: copyleft-next-0.3.1
# Unpack the stderr file that tasks/systemd/run wrote into dir/cgroup/*,
# dir/unit and dir/stderr, and print kernel, tool exit status, start
# timestamp and elapsed seconds separated by tabs.
BEGIN {
	split("cpu.stat cpu.pressure memory.peak memory.swap.peak memory.pressure memory.events memory.stat io.pressure io.stat pids.peak unit cgroup", files, " ")
	for (i in files) {
		cgroup[files[i]] = dir "/cgroup/" files[i]
		printf "" > cgroup[files[i]]
	}
	unit_file = dir "/unit"
	stderr_file = dir "/stderr"
	printf "" > unit_file
	printf "" > stderr_file
}
/^tool: EXIT_STATUS=/ {
	exit_status = substr($0, 19)
	next
}
/^\$+ / { next }
/^unit: / {
	line = substr($0, 7)
	if (index(line, "machine.kernel:") == 1) {
		ran = substr(line, 16)
	} else if (index(line, "ExecMainStartTimestamp=") == 1) {
		timestamp = substr(line, 24)
	} else if (index(line, "ExecMainStartTimestampMonotonic=") == 1) {
		start_us = substr(line, 33) + 0
	} else if (index(line, "ExecMainExitTimestampMonotonic=") == 1) {
		stop_us = substr(line, 32) + 0
	} else if (index(line, "ExecStart=") == 1) {
		if (filename != "")
			sub(/ --filename [^ ]*/, " --filename " filename, line)
		print line > unit_file
	} else {
		colon = index(line, ":")
		if (colon > 0) {
			name = substr(line, 1, colon - 1)
			if (name in cgroup)
				print substr(line, colon + 1) >> cgroup[name]
		}
	}
	next
}
{ print > stderr_file }
END {
	seconds = (stop_us >= start_us) ? sprintf("%.4f", (stop_us - start_us) / 1000000) : "0"
	printf "%s\t%s\t%s\t%s\n", ran, exit_status, timestamp, seconds
}
