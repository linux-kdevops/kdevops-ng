# SPDX-License-Identifier: copyleft-next-0.3.1
# The lines of b4 prep --show-info a workflow reads, as facts.
s/^branch: /branch=/p
s/^(base|start|end)-commit: /\1_commit=/p
s/^change-id: /change_id=/p
