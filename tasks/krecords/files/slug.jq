# SPDX-License-Identifier: copyleft-next-0.3.1
.model | ascii_downcase | gsub("[^a-z0-9]+"; "-") | gsub("^-|-$"; "")
