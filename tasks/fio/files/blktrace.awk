# SPDX-License-Identifier: copyleft-next-0.3.1
# The first table of btt's report: from a request queued (Q) or issued
# to the driver (D) until it completed (C), in seconds.
$1 ~ /^(D2C|Q2C)$/ && NF == 5 && !seen[$1]++ {
	printf "blk_%s_mean\t%d\tns\tlower\n", tolower($1), $3 * 1e9
	printf "blk_%s_max\t%d\tns\tlower\n", tolower($1), $4 * 1e9
}
