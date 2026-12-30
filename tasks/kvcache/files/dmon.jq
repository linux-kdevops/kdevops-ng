# SPDX-License-Identifier: copyleft-next-0.3.1
# nvidia-smi dmon prints a line each second: the watts of a column sum
# to joules. A column the GPU does not report holds "-".
split("\n") as $lines
| def words: [splits(" +") | select(. != "")];
($lines | map(select(startswith("# gpu"))) | first // "" | ltrimstr("#") | words) as $names
| [$lines[] | select(test("^ *[0-9]")) | words
	| [$names, .] | transpose | map({(.[0] // "none"): .[1]}) | add] as $rows
| def column($name): [$rows[] | .[$name] | select(. != null and . != "-") | tonumber];
(column("sm") | select(length > 0)
	| ["gpu_utilization_mean", add / length, "%", "higher"],
		["gpu_utilization_peak", max, "%", "higher"]),
(column("pwr") | select(length > 0)
	| ["gpu_power_mean", add / length, "W", "lower"],
		["gpu_power_peak", max, "W", "lower"],
		["gpu_energy", add, "J", "lower"],
		(select(add > 0)
			| ["completion_tokens_per_joule", $summary[0].completion_tokens / add,
				"1/J", "higher"])),
(column("gtemp") | select(length > 0)
	| ["gpu_temperature_before", first, "C", "lower"],
		["gpu_temperature_after", last, "C", "lower"],
		(if last != first then ["gpu_temperature_delta", last - first, "C", "lower"] else empty end),
		["gpu_temperature_peak", max, "C", "lower"]),
(column("pclk") | select(length > 0)
	| ["gpu_clock_mean", add / length, "MHz", "higher"],
		["gpu_clock_min", min, "MHz", "higher"]),
(column("pviol") | select(length > 0)
	| ["gpu_power_violation_peak", max, "%", "lower"]),
(column("tviol") | select(length > 0)
	| ["gpu_thermal_violation_peak", max, "", "lower"])
| @tsv
