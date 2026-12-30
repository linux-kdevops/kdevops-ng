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
def pcie_int($k):
	$k | test("(_width|_node|^aspm_|^pcipm_|^clkpm$|mps|mrrs|^ext_tag$|^relax_ord$|^no_snoop$)");
def speed_gts($s):
	($s // "") | if test("^[0-9]+(\\.[0-9]+)?") then capture("^(?<n>[0-9]+(\\.[0-9]+)?)").n | tonumber else null end;
def link_downgraded($p):
	(speed_gts($p.current_link_speed)) as $cs
	| (speed_gts($p.max_link_speed)) as $ms
	| ($p.current_link_width) as $cw
	| ($p.max_link_width) as $mw
	| (if $cs != null and $ms != null and $cs > 0 and $ms > 0 then $cs < $ms else null end) as $sd
	| (if ($cw | type) == "number" and ($mw | type) == "number" and $cw > 0 and $cw < 255 and $mw > 0 and $mw < 255 then $cw < $mw else null end) as $wd
	| if $sd == null and $wd == null then {}
	  elif ($sd == true) and ($wd == true) then {link_downgraded: "speed+width"}
	  elif $sd == true then {link_downgraded: "speed"}
	  elif $wd == true then {link_downgraded: "width"}
	  else {link_downgraded: "no"} end;
def nvme_product($c; $m):
	(($c.subnqn // "")
		| (capture("^nqn\\.1994-11\\.com\\.samsung:nvme:(?<p>[A-Za-z0-9_-]+):") // null)
		| .p // "") as $p
	| if $p != "" and $p != (($c.sn // "") | text) and (($m | contains($p)) | not)
	  then {product: $p} else {} end;
($ns[0] // {}) as $n | ($ctrl[0] // {}) as $c
| (($ARGS.named.pcie // "") | split("\n")
	| map(select(. != "") | (capture("^(?<key>[a-z0-9_]+):(?<value>.*)$") // empty)
		| .value |= text
		| select(.value != "")
		| if pcie_int(.key) and (.value | test("^-?[0-9]+$")) then .value |= tonumber else . end)
	| sort_by(.key) | from_entries) as $pcie
| ($model | text) as $m
| {model: $m, size: (($size | text | tonumber) * 512)}
+ nvme_product($c; $m)
+ ($firmware | split("\n")[0] // "" | named("firmware"))
+ ($transport | split("\n")[0] // "" | named("transport"))
+ {queue: ($queue | split("\n")
	| map(select(. != "") | capture("^queue/(?<key>[^:]+):(?<value>.*)$")
		| .value |= text)
	| sort_by(.key) | from_entries)}
+ (if ($pcie | length) > 0 then {pcie: ($pcie + link_downgraded($pcie))} else {} end)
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
