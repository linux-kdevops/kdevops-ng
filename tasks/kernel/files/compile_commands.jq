# SPDX-License-Identifier: copyleft-next-0.3.1
# The compile_commands.json of the build in $tree, for the same sources
# in $directory. kbuild names a source as ../ of the build, so each
# command stays one of $tree's build, where the generated headers are,
# and reads its sources and their headers in $directory. A file kbuild
# generated stays where the build has it.
map((.file | select(startswith($tree + "/") and (startswith($tree + "/build/") | not)))
	|= $directory + ltrimstr($tree)
	| .command |= gsub("(?<before>^|[ I=])\\.\\./"; "\(.before)\($directory)/"))
