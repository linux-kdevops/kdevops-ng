# SPDX-License-Identifier: copyleft-next-0.3.1
# kbuild names a source as ../ of the build, so a command stays one of
# $tree's build and reads its sources in $directory. A file kbuild
# generated stays where the build has it.
map((.file | select(startswith($tree + "/") and (startswith($tree + "/build/") | not)))
	|= $directory + ltrimstr($tree)
	| .command |= gsub("(?<before>^|[ I=])\\.\\./"; "\(.before)\($directory)/"))
