# SPDX-License-Identifier: copyleft-next-0.3.1
# timestamp_ms is when fio wrote the document, which ends the run.
[
	(.jobs[0].job_start / 1000 | floor | todate),
	((.timestamp_ms - .jobs[0].job_start) / 1000 | round),
	([.jobs[].error] | max)
] | @tsv
