# SPDX-License-Identifier: copyleft-next-0.3.1
# The rust-project.json of the build in $tree, for the same sources in
# $directory: a source is $directory's, and the build and what it made
# stay $tree's.
walk(if type == "string" and startswith($tree + "/")
		and (ltrimstr($tree) | test("^/build(/|$)") | not) then
	$directory + ltrimstr($tree)
end)
