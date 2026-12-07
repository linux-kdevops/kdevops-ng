# SPDX-License-Identifier: copyleft-next-0.3.1
# The fields of Documentation/block/stat.rst, in sectors of 512 bytes.
# They count every process of the machine, not the server alone.
def counted($field): [$after, $before]
	| map([scan("[0-9]+") | tonumber][$field]) | .[0] - .[1];
["device_read_ios", counted(0), "count", "lower"],
["device_read_bytes", counted(2) * 512, "B", "lower"],
["device_write_ios", counted(4), "count", "lower"],
["device_write_bytes", counted(6) * 512, "B", "lower"]
| @tsv
