# SPDX-License-Identifier: copyleft-next-0.3.1
# What the device's SMART log counted over a run, from the log before
# and after it. A data unit is 1000 sectors of 512 bytes, and the log
# rounds up to one. The temperature is in kelvin, before and after the
# run when both logs hold it.
# The log counts every process of the machine. A device that gave no
# log gives no metric.
($before[0] // {}) as $b | ($after[0] // {}) as $a
| def counter_delta($field; $name; $scale; $unit):
	if ($b | has($field)) and ($a | has($field)) and $a[$field] > $b[$field] then
		[$name, ($a[$field] - $b[$field]) * $scale, $unit, "lower"]
	else empty end;
def gauge_diff($field; $name; $unit; $better):
	if ($b | has($field)) and ($a | has($field)) and $a[$field] != $b[$field] then
		[$name + "_before", $b[$field], $unit, $better],
		[$name + "_after", $a[$field], $unit, $better],
		[$name + "_delta", $a[$field] - $b[$field], $unit, $better]
	else empty end;
if ($b | has("data_units_read")) and ($a | has("data_units_read")) then
	["smart_read_commands", $a.host_read_commands - $b.host_read_commands, "count", "lower"],
	["smart_read_bytes", ($a.data_units_read - $b.data_units_read) * 512000, "B", "lower"],
	["smart_write_commands", $a.host_write_commands - $b.host_write_commands, "count", "lower"],
	["smart_write_bytes", ($a.data_units_written - $b.data_units_written) * 512000, "B", "lower"],
	counter_delta("media_errors"; "smart_media_errors"; 1; "count"),
	counter_delta("num_err_log_entries"; "smart_num_err_log_entries"; 1; "count"),
	counter_delta("controller_busy_time"; "smart_controller_busy_time"; 60; "s"),
	counter_delta("power_on_hours"; "smart_power_on_hours"; 3600; "s"),
	counter_delta("unsafe_shutdowns"; "smart_unsafe_shutdowns"; 1; "count"),
	gauge_diff("critical_warning"; "smart_critical_warning"; "count"; "lower"),
	gauge_diff("avail_spare"; "smart_avail_spare"; "%"; "higher"),
	gauge_diff("percent_used"; "smart_percent_used"; "%"; "lower"),
	if ($b | has("temperature")) and ($a | has("temperature")) then
		["smart_temperature_before", $b.temperature, "K", "lower"],
		["smart_temperature_after", $a.temperature, "K", "lower"],
		if $a.temperature != $b.temperature then
			["smart_temperature_delta", $a.temperature - $b.temperature, "K", "lower"]
		else empty end
	elif ($a | has("temperature")) then
		["smart_temperature", $a.temperature, "K", "lower"]
	else empty end
else empty end
| @tsv
