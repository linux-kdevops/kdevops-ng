# SPDX-License-Identifier: copyleft-next-0.3.1
# The device under test as a record names it, from what before kept.
# sysfs counts size in sectors of 512 bytes. queue is the block layer's
# view, each attribute as sysfs prints it. nvme is what Identify
# reports of the controller and the namespace that sysfs does not show,
# and smart what the SMART log counted before the run. filesystem is
# findmnt's FSTYPE and OPTIONS of the file system a run was on.
# No field identifies one device: no serial number, NQN or GUID.
def text: gsub("^\\s+|\\s+$"; "");
def named($name): text | if . == "" then {} else {($name): .} end;
($ns[0] // {}) as $n | ($ctrl[0] // {}) as $c
| {model: ($model | text), size: (($size | text | tonumber) * 512)}
+ ($firmware | split("\n")[0] // "" | named("firmware"))
+ ($transport | split("\n")[0] // "" | named("transport"))
+ {queue: ($queue | split("\n")
	| map(select(. != "") | capture("^queue/(?<key>[^:]+):(?<value>.*)$")
		| .value |= text)
	| sort_by(.key) | from_entries)}
+ (($n | {nsze, ncap, nsfeat, flbas, mc, dpc, dps, nmic, dlfeat, nawun,
		nawupf, nacwu, nabsn, nabo, nabspf, noiob, npwg, npwa, npdg,
		npda, nows}
	+ ($n | (.lbafs // [])[(.flbas // 0) % 16] // {} | {lbads: .ds, ms})
	+ ($c | {vid, ssvid, ver, cntrltype, cmic, mdts, ctratt, oncs, vwc,
		awun, awupf, acwu, sqes, cqes, nn, sgls})
	| with_entries(select(.value != null)))
	| if . == {} then {} else {nvme: .} end)
+ (($smart[0] // {}) | {critical_warning, temperature, avail_spare,
		spare_thresh, percent_used, data_units_read, data_units_written,
		host_read_commands, host_write_commands, controller_busy_time,
		power_cycles, power_on_hours, unsafe_shutdowns, media_errors,
		num_err_log_entries}
	| with_entries(select(.value != null))
	| if . == {} then {} else {smart: .} end)
+ ($filesystem | text | capture("^(?<type>\\S+)\\s+(?<options>\\S+)$")
	// null | if . then {filesystem: (.options |= split(","))} else {} end)
