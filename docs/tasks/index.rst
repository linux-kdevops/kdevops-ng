.. SPDX-License-Identifier: copyleft-next-0.3.1

=====
Tasks
=====

A :term:`task <Task>` is a `Bash`_ executable under :src:`tasks`. It holds the
commands a :term:`developer <Developer>` would type to reach one goal. You can
run a task by hand, and its ``--help`` prints the one form that the task's
arguments take:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/build --help
   Usage: tasks/kernel/build --directory DIR [-- ARGUMENT...]

   Build the Linux tree in DIR, in its build/, as the .config there says:

     tasks/kernel/build --directory ~/linux

A task's log is a :term:`transcript <Transcript>`. The transcript shows each
command after a ``$`` prompt, exactly as the command ran, followed by the
command's output. A command line copied from the transcript does the same in
a terminal, so you can reproduce a failed run from its log. An
:term:`option <Option>` keeps the name that its :term:`tool <Tool>` gives the
argument. For example, ``--directory`` is the name :cmd:`make` gives it.

A task whose usage line ends in ``[-- ARGUMENT...]`` hands its tool what
follows ``--``, after the task's own arguments. A run with such arguments
files no :term:`record <Record>`:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/sparse --directory ~/linux --file init/main.o -- V=1

.. toctree::
   :maxdepth: 1

   b4
   blktests
   dracut
   fio
   fstests
   git
   kernel
   knix
   krecords
   libguestfs
   lorefetch
   nix
   nvme
   pynfs
   qemu
   qemu-system
   smatch
   sparse

.. _tasks-unit:

Systemd unit of a task
======================

Task output
-----------

A task runs its tool as a `unit`_ of your `service manager`_. The unit is
named after the task and the task's process ID, as
``kernel-build-12345.service``. The task shows the tool's output as the tool
prints it. The task succeeds when the tool ran. The task also succeeds when a
check or a test found something, because the check or the test has run. The
findings are written to the record, together with the tool's own exit status,
and are not a failure of the task. The task fails when the tool could not
start, crashed or was stopped.

systemd writes the tool's output to two files in ``build/logs/`` of
the :term:`tree <Tree>`, in a directory named after the task:

.. code-block:: text

   build/logs/
   ├── kernel-build/
   │   ├── stdout                what make printed
   │   └── stderr                its warnings and errors
   ├── kernel-sparse/
   │   └── init/main.o/          a task that checks one object or file
   │       ├── stdout
   │       └── stderr
   └── kernel-checkpatch/
       ├── stdout
       └── stderr

Each run of a task starts with both files empty. The files therefore hold the
output of the last run of the task. :cmd:`krecord` reads them when the tool
exits (:doc:`/records`). To follow a run from another terminal:

.. code-block:: console
   :class: cmd-host

   $ tail --follow build/logs/kernel-build/stdout

To show the unit's command line and its resource usage, which covers processor
time and memory:

.. code-block:: console
   :class: cmd-host

   $ systemctl --user status 'kernel-build-*'

Unit settings
-------------

The command line that a task logs for its tool holds the unit's settings. Each
setting is an option of :cmd:`systemd-run`. With these settings, the unit:

- runs in the directory that the task works in;
- sees that directory and your home read-only;
- writes only where the task's tool keeps what it makes, as ``build/`` of a
  Linux tree, and in ``~/.local/state``, which holds the records.

The ``ExecStopPost=`` setting among them is the :cmd:`krecord` command line
that writes the run's record (:doc:`/records`). krecord writes no record for
a run that a signal ended, as with ``Ctrl+C``, a stopped unit or
``RuntimeMaxSec``. The tool of such a run was stopped before it exited.

A `drop-in`_ of your own changes a setting or adds one. A drop-in in the
directory named after the task, followed by a dash, applies to every run of
the task:

.. code-block:: console
   :class: cmd-host

   $ mkdir --parents --verbose ~/.config/systemd/user/kernel-build-.service.d

.. code-block:: ini
   :caption: ~/.config/systemd/user/kernel-build-.service.d/limits.conf

   [Service]
   MemoryHigh=16G
   RuntimeMaxSec=2h

.. code-block:: console
   :class: cmd-host

   $ systemctl --user daemon-reload

While a task runs, :cmd:`systemctl` ``--user status`` lists the drop-ins that
its unit loaded. These are the settings most useful for a build:

.. list-table::
   :header-rows: 1
   :widths: 18 37 45

   * - Setting
     - Example
     - Effect
   * - :cmd:`MemoryHigh=`
     - ``MemoryHigh=16G``
     - Slows the build down above 16G of memory, without killing it.
   * - :cmd:`MemoryMax=`
     - ``MemoryMax=24G``
     - Has the kernel kill a process of the build above 24G.
   * - :cmd:`OOMPolicy=`
     - ``OOMPolicy=kill``
     - Ends the whole build when the kernel kills one of its processes
       for lack of memory. With the default policy, make goes on.
   * - :cmd:`CPUQuota=`
     - ``CPUQuota=800%``
     - Limits the build to the processor time of 8 processors.
   * - :cmd:`CPUWeight=`
     - ``CPUWeight=20``
     - Gives the build a fifth of the default share when processes
       contend for the processors. The desktop then stays responsive.
   * - :cmd:`Nice=`
     - ``Nice=10``
     - Lowers the build's scheduling priority.
   * - :cmd:`TasksMax=`
     - ``TasksMax=4096``
     - Caps the number of processes and threads.
   * - :cmd:`RuntimeMaxSec=`
     - ``RuntimeMaxSec=2h``
     - Fails the build after two hours.
   * - :cmd:`ReadWritePaths=`
     - ``ReadWritePaths=%h/.cache/ccache``
     - Lets the build write one more directory, here a compiler cache
       in your home.
   * - :cmd:`Environment=`
     - ``Environment=CCACHE_DIR=%h/.cache/ccache``
     - Sets a variable for make. The unit inherits no variable from your
       shell.
   * - :cmd:`Slice=`
     - ``Slice=build.slice``
     - Puts the build in a slice of your own. The slice's limits then
       apply to all the units in it together.

.. _drop-in: https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html#Description

.. _Bash: https://www.gnu.org/software/bash/
.. _service manager: https://www.freedesktop.org/software/systemd/man/latest/systemd.html
.. _unit: https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
