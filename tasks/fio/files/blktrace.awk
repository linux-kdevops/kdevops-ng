# SPDX-License-Identifier: copyleft-next-0.3.1
# The first table of btt's report: block layer stage latencies from
# queue (Q), get request (G), insert (I), driver issue (D) to completion
# (C), in seconds.
$1 ~ /^(Q2G|G2I|I2D|D2C|Q2C)$/ && NF == 5 && !seen[$1]++ {
	printf "blk_%s_mean\t%d\tns\tlower\n", tolower($1), $3 * 1e9
	printf "blk_%s_max\t%d\tns\tlower\n", tolower($1), $4 * 1e9
}
