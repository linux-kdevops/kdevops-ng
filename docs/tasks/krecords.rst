.. SPDX-License-Identifier: copyleft-next-0.3.1

========
krecords
========

The records of :doc:`/records` are a Git repository, and two
:term:`tasks <Task>` commit them, each record directory apart. Nothing
pushes: you do, to wherever you publish them.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/krecords/changed --directory ~/.local/state/krecords --since 0
   changed=linux/v7.4/v7.4-rc3-230-g4405c18c95d2
   changed=linux/2026/11/20/20261119-bug-nvme-mpath-set-live-srcu-v6-0-da85b18b274b@linux.dev
   $ tasks/krecords/commit --directory ~/.local/state/krecords \
       --path linux/v7.4/v7.4-rc3-230-g4405c18c95d2 --ran "blktests nvme"
   committed=0123456789abcdef0123456789abcdef01234567

:src:`changed <tasks/krecords/changed>` lists the record directories with
a file changed, and not committed, at ``--since`` or later, a base or a
commit alone before a series. The time is seconds since the epoch, or
``2026-11-10T09:12:03Z``, as a record writes one. A step takes the time
before it files and asks after: it commits the records it filed, and not
the records of a step that filed at the same time, whose commit says what
that step ran. ``--since 0`` takes all, as the first run over an existing tree
does. A series that was only fetched, with no record of a build or a
test, is left out, and so is a ``.NAME.XXXXXXXX.tmp``, the file
:cmd:`krecord` writes before it renames it and a killed one leaves. The
task commits none of them, and writes no ``.gitignore`` in your
repository.

:src:`commit <tasks/krecords/commit>` commits one directory as you, with
your ``Signed-off-by``. A base or a commit takes its name as the subject,
``linux: v7.4-rc3-230-g4405c18c95d2``. A series takes its cover letter's
subject without the ``[PATCH ...]`` tag, cut to 72 columns, and its body
holds the full subject, the Message-ID, each commit the series became
with its base, and what ran. A rerun that adds to the same files is
a commit of its own, and a directory with no change prints
``committed=no``. A lock in the repository's ``.git`` has records filed
by machines at once commit one at a time.

.. _requirements-krecords:

Requirements
============

:cmd:`git` and :cmd:`jq`, as in :ref:`requirements-b4`.
