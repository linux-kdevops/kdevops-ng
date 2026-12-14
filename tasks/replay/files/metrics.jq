# SPDX-License-Identifier: copyleft-next-0.3.1
# Replay metrics from syscall_replayer --summary JSON.
["replay_records", .records, "count", "higher"],
["replay_ok", .ok, "count", "higher"],
["replay_failed", .failed, "count", "lower"],
["replay_mismatch", .mismatch, "count", "lower"],
["replay_bytes_read", .bytes_read, "B", "higher"],
["replay_elapsed", (.elapsed_ns / 1000000000), "s", "lower"]
| @tsv
