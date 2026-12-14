.. SPDX-License-Identifier: copyleft-next-0.3.1

=====
Tasks
=====

A :term:`task <Task>` is a `Bash`_ executable under :src:`tasks`. It holds the
commands a :term:`developer <Developer>` would type to reach one goal. You can
run a task by hand. Its ``--help`` prints the one form that the task's
arguments take. A run in any other form prints the same and exits with
status 2:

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
follows ``--``, after the task's own arguments:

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
   kvcache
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

A task is plain commands. It runs its tool in your terminal, starts no
`unit`_ of your `service manager`_, keeps no output file and writes no
:term:`record <Record>`. Other tasks do that work for it:

- :src:`tasks/systemd/run` runs any task as a unit and keeps the task's
  output (:ref:`tasks-run`).
- A record task writes the record of a run afterwards (:ref:`tasks-record`).
- The ``start`` task of a test suite starts a unit that the disk of the
  machine under test holds (:doc:`blktests`, :doc:`fstests`, :doc:`pynfs`).

The workflows use all three kinds of task (:doc:`/engines/dagu`).

.. _tasks-run:

Run a task as a unit
--------------------

:src:`tasks/systemd/run` runs a task as a unit of your service manager.
``--directory`` names the directory that keeps the task's output, and the
task's command line follows ``--``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/systemd/run --directory ~/linux/build/logs/kernel-build \
       --property=ReadWritePaths=$HOME/linux/build -- \
       tasks/kernel/build --directory ~/linux

The unit writes the task's standard output to ``stdout`` and its standard
error to ``stderr`` in that directory. ``tasks/systemd/run`` makes the
directory, empties both files and shows each file as it grows. It exits with
the status of the task. As the unit stops, it adds lines to ``stderr``, each
after ``unit:``. These lines hold the resource usage of the run, the
machine's processors and memory, the unit's command line and the task's exit
status.

The unit is named after the task and the process ID of ``tasks/systemd/run``,
as ``kernel-build-12345.service``. An interrupt of ``tasks/systemd/run``, as
``Ctrl+C``, stops the unit. Where root runs ``tasks/systemd/run``, as in a
machine under test, the unit belongs to the system's service manager.

The unit receives ``PATH`` and ``HOME`` from your environment, and no other
variable. An argument before ``--`` is an option of :cmd:`systemd-run`. Give
a variable that the tool reads as such an option:

.. code-block:: console
   :class: cmd-host

   $ tasks/systemd/run --directory ~/linux/build/logs/kernel-build \
       --property=ReadWritePaths=$HOME/linux/build \
       --setenv=LLVM=1 -- tasks/kernel/build --directory ~/linux

``--unit=NAME`` among those options gives the unit a name of your own. When
a unit of that name is still running, ``tasks/systemd/run`` starts no second
unit. It waits for the running unit, shows its output and exits with its
status.

.. _tasks-record:

Record of a run
---------------

A record task writes the record of a run, after the run. The record
task is:

- :src:`tasks/krecords/run` for a task that ran as a unit, from the
  directory that ``tasks/systemd/run`` left (:ref:`krecords-run`).
- :src:`tasks/kernel/record` for a check of :doc:`kernel`, from the same
  directory (:ref:`kernel-record`).
- :src:`tasks/fio/record` for a run of :doc:`fio`, from the same directory.
- ``record`` of :doc:`blktests`, :doc:`fstests` and :doc:`pynfs` for a run
  of the suite, from the results that the suite left in the machine.
- :src:`tasks/lorefetch/record` for the series that :doc:`lorefetch`
  fetched.

The tool of a check may exit with a nonzero status for what it found. The
task of such a check succeeds when the tool ran, whatever the tool found. It
fails when the tool could not start, crashed or was stopped. The task prints
the exit status of its tool on its standard error, as ``tool:
EXIT_STATUS=2``. The record holds that status and the findings.

Task output
-----------

The workflows keep the output of each task that they run as a unit under
``build/logs/`` of the :term:`tree <Tree>`, in a directory named after the
task:

.. code-block:: text

   build/logs/
   ├── qemu-configure/
   │   ├── stdout                what configure printed
   │   └── stderr                its warnings and errors
   └── qemu-build/
       ├── stdout
       └── stderr

Each run of a task starts with both files empty. The files therefore hold the
output of the last run of the task. To follow a run from another terminal:

.. code-block:: console
   :class: cmd-host

   $ tail --follow ~/qemu/build/logs/qemu-build/stdout

To show the unit's command line and its resource usage, which covers processor
time and memory:

.. code-block:: console
   :class: cmd-host

   $ systemctl --user status 'qemu-build-*'

Unit settings
-------------

The command line that ``tasks/systemd/run`` logs for :cmd:`systemd-run` holds
the unit's settings. With these settings, the unit:

- runs in the directory that ``tasks/systemd/run`` was started in;
- sees every home directory read-only;
- may write the directory that ``--directory`` names.

Each further path that the task writes is one more option before ``--``, as
``--property=ReadWritePaths=/home/user/linux/build``. The shell expands no
``~`` inside the option, and :cmd:`systemd-run` takes the path as it is
written. Give an absolute path.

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
     - Sets a variable for make.
   * - :cmd:`Slice=`
     - ``Slice=build.slice``
     - Puts the build in a slice of your own. The slice's limits then
       apply to all the units in it together.

.. _drop-in: https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html#Description

.. _Bash: https://www.gnu.org/software/bash/
.. _service manager: https://www.freedesktop.org/software/systemd/man/latest/systemd.html
.. _unit: https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
