# SPDX-License-Identifier: copyleft-next-0.3.1
# The device under test as a record names it, from what fio-job@.service
# kept. sysfs counts size in sectors of 512 bytes. queue is the block
# layer's view, each attribute as sysfs prints it. nvme is what Identify
# reports of the controller and the namespace that sysfs does not show.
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
