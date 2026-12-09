.. SPDX-License-Identifier: copyleft-next-0.3.1

=========
lorefetch
=========

Watching a list for patches means running a search of `lore.kernel.org`_
again as new mail arrives. `lorefetch`_ runs that search. It fetches the
mail that a query matches into a maildir, and answers the archive's
anti-bot challenge on the way. A second run fetches only the mail that the
maildir lacks.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ lorefetch --query 'l:linux-nvme AND s:PATCH AND NOT s:Re AND \
       d:3.days.ago..' --maildir ~/.local/state/lore/nvme

The query is the one :cmd:`lei` takes. `lei-q(1)`_ lists the search
terms in its "SEARCH TERMS" section, and Xapian's `query parser`_
documents the syntax beneath them.

No :term:`distribution <Distribution>` ships lorefetch. Three
:term:`tasks <Task>` build it in its :term:`tree <Tree>`, install it for
you alone without root, and remove it again, as the :doc:`sparse <sparse>`
tasks do. The tree is the ``dagomez/main`` branch of a fork. The fork has
one change that the upstream tree has not merged yet: the second run that
fetches only new mail.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ git clone --branch dagomez/main \
       https://github.com/dagomez137/lorefetch.git ~/lorefetch
   $ tasks/lorefetch/build --directory ~/lorefetch
   $ tasks/lorefetch/install --directory ~/lorefetch
   $ tasks/lorefetch/uninstall

:src:`build <tasks/lorefetch/build>` runs :cmd:`go build`, which needs
nothing from the network, because the tool uses only Go's own library.
The binary is ``build/lorefetch`` of the tree.
:src:`install <tasks/lorefetch/install>` puts the binary under
``~/.local/lib/lorefetch`` and links ``~/.local/bin/lorefetch`` to it.
Beside the binary, the task writes two files:

- ``version``, the commit the tree is at, as :cmd:`git` ``describe``
  names it
- ``url``, the URL of that commit, which is empty when no remote of the
  tree with an https address has the commit

The tasks run the lorefetch that ``PATH`` has, which is this install or
the lorefetch of the flake's shell.
:src:`fetch <tasks/lorefetch/fetch>` writes that lorefetch's build to
``build/logs/lorefetch-fetch/tools`` of the Linux tree as it starts, and
a :term:`record <Record>` names it.

Fetch the mail of a MAINTAINERS entry
=====================================

:src:`fetch <tasks/lorefetch/fetch>` fetches the mail of the patch series
that change a file of one entry in the kernel's ``MAINTAINERS`` file,
whichever list the series were posted to. The task takes three options: the
Linux tree, whose ``MAINTAINERS`` it reads, the name of a kernel profile
(:doc:`kernel`), and the maildir. The second line of the profile names the
entry:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/lorefetch/fetch --directory ~/linux \
       --profile nvm-express-driver \
       --maildir ~/.local/state/lore/nvm-express-driver
   $ tasks/lorefetch/record --directory ~/linux \
       --maildir ~/.local/state/lore/nvm-express-driver

The task makes one search term of each ``F:`` line of the entry, and
joins the terms. lore matches each term against the names of the files
that a patch changes. The task prints the query on one line, and keeps
it as ``build/logs/lorefetch-fetch/query`` of the tree. Wrapped, the
query is:

.. code-block:: text

   (dfn:Documentation/ABI/stable/sysfs-nvme OR
    dfn:Documentation/admin-guide/nvme-multipath.rst OR
    dfn:Documentation/fault-injection/nvme-fault-injection.rst OR
    dfn:Documentation/nvme OR dfn:drivers/nvme/common OR
    dfn:drivers/nvme/host OR dfn:include/linux/nvme-auth.h OR
    dfn:include/linux/nvme-fc-driver.h OR dfn:include/linux/nvme-fc.h OR
    dfn:include/linux/nvme-keyring.h OR dfn:include/linux/nvme-rdma.h OR
    dfn:include/linux/nvme-tcp.h OR dfn:include/linux/nvme.h OR
    dfn:include/uapi/linux/nvme_ioctl.h)
   AND s:PATCH AND NOT s:Re AND NOT s:FAILED
   AND NOT t:stable@vger.kernel.org AND d:30.days.ago..

A directory term takes in everything below the directory. A pattern
such as ``include/linux/nvme-*.h`` becomes one term for each file that it
matches in the tree today. A file that a later kernel adds is found once
the tree has it. The entry's ``X:``, ``N:`` and ``K:`` lines are not used,
because lore has no search term for them, so the maildir holds a little
more mail. The query keeps patches. It leaves out what the stable
maintainers send to the stable list: their review series and the mails
that say a patch failed to apply. The entry's maintainers do not review
those series and mails, although they change the same files. A thread
that has such a mail among the replies to a patch that the query keeps is
fetched whole.

A first run looks back 30 days, since an older series has already been
reviewed or dropped. The maildir keeps what each run fetches. The query
does not change between runs, and lorefetch then asks only for the mail
that arrived since the last run.

lorefetch's own ``.lorefetch-cache.gob`` in the maildir is the only
state, so removing the maildir starts the fetch over. The fetch has no
record, because kresults' format has no command for it.

The ``lore`` workflow runs ``fetch`` and then ``record``, with
``~/.local/state/lore/NAME`` as the maildir, where ``NAME`` is the
profile's name. It runs ``fetch`` as a unit (:ref:`tasks-run`) that sees
the tree read-only, and may write ``build/`` of the tree and
``~/.local/state``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start lore -- \
       directory=~/linux profile=nvm-express-driver

A timer of yours runs the task again. The timer below runs it once an
hour, from a checkout of kdevops-ng in ``~/kdevops-ng``:

.. code-block:: ini
   :caption: ~/.config/systemd/user/lore-fetch.service

   [Service]
   Type=oneshot
   Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin
   ExecStart=%h/kdevops-ng/tasks/lorefetch/fetch --directory %h/linux \
       --profile nvm-express-driver \
       --maildir %h/.local/state/lore/nvm-express-driver

.. code-block:: ini
   :caption: ~/.config/systemd/user/lore-fetch.timer

   [Timer]
   OnCalendar=hourly
   Persistent=true

   [Install]
   WantedBy=timers.target

.. code-block:: console
   :class: cmd-host

   $ systemctl --user daemon-reload
   $ systemctl --user enable --now lore-fetch.timer

:src:`record <tasks/lorefetch/record>` writes each series of the maildir as
a :term:`record <Record>`, with kresults' :cmd:`krecord` ``lore``. It reads
the query and the build of lorefetch that ``fetch`` kept in
``build/logs/lorefetch-fetch/`` of the tree. The record is stored under the
series' Message-ID, and holds what the first message of the series says
about it (:doc:`/records`). kresults' site then lists the series as fetched,
and the tasks of :doc:`b4 <b4>` take the Message-ID from there. The mail
stays in the maildir. The task leaves a series that already has a record as
it is, so the task can run after every fetch.

.. _requirements-lorefetch:

Requirements
============

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install golang-go git

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install golang git

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install golang-go git

.. _lei-q(1): https://public-inbox.org/lei-q.html
.. _lore.kernel.org: https://lore.kernel.org
.. _lorefetch: https://github.com/jwdevantier/lorefetch
.. _query parser: https://xapian.org/docs/queryparser.html
