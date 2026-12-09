# SPDX-License-Identifier: copyleft-next-0.3.1
$0 == entry { on = 1; next }
on && !NF { exit }
on && $1 == "F:" { print $2 }
