# SPDX-License-Identifier: copyleft-next-0.3.1
# What the device's SMART log counted over a run, from the log before
# and after it. A data unit is 1000 sectors of 512 bytes, and the log
# rounds up to one. The temperature is the one after the run, in kelvin.
# The log counts every process of the machine. A device that gave no
# log gives no metric.
($before[0] // {}) as $b | ($after[0] // {}) as $a
| if ($b | has("data_units_read")) and ($a | has("data_units_read")) then
	["smart_read_commands", $a.host_read_commands - $b.host_read_commands, "count", "lower"],
	["smart_read_bytes", ($a.data_units_read - $b.data_units_read) * 512000, "B", "lower"],
	["smart_write_commands", $a.host_write_commands - $b.host_write_commands, "count", "lower"],
	["smart_write_bytes", ($a.data_units_written - $b.data_units_written) * 512000, "B", "lower"],
	["smart_temperature", $a.temperature, "K", "lower"]
else empty end
| @tsv
