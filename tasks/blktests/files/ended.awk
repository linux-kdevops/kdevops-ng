# SPDX-License-Identifier: copyleft-next-0.3.1
# Print each test a group's run got through, from what check printed.
# The last test stays out unless it has no status and crashed names it.
# With wedged set every test is printed, and the one it names.
BEGIN { split(crashed, names, "\n"); for (n in names) cut[names[n]] = 1 }
/^[A-Za-z0-9_]+\/[0-9]+ / {
	name = $1
	if (!(name in seen)) { seen[name] = 1; order[++count] = name }
	last = name
	running = ($0 !~ /\[[^]]*\][[:space:]]*$/)
}
END {
	for (i = 1; i <= count; i++)
		if (wedged != "" || order[i] != last || (running && (last in cut)))
			print order[i]
	if (wedged != "")
		print wedged
}
