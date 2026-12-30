.. SPDX-License-Identifier: copyleft-next-0.3.1

===
fio
===

`fio`_ runs a job against a device and reports what it measured. fio runs
on the kernel under test, in one of two places: in a guest that boots that
kernel (:doc:`/getting-started/guest`), or on a host booted into it, with a
device of the host's own. Both places use the same tasks and the same
files.

The tasks run the fio that ``PATH`` has. On your host, that fio is the
distribution's package, the build in the flake's shell, or a build of
your tree. The two tasks below build fio from your tree and install it
for you alone in ``~/.local/lib/fio``, with a link in ``~/.local/bin``. A
guest's disk has its own build, which :src:`tasks/libguestfs/fio` makes
with the guest's compiler and libraries and links to
``/usr/local/bin/fio``, first on the guest's ``PATH`` (:doc:`libguestfs`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/fio/build --directory ~/fio
   $ tasks/fio/install --directory ~/fio

Both builds take the options of :src:`tasks/fio/files/configure`, so the
two builds differ only by the libraries they link. The option
``--disable-native`` keeps a build from being tuned to the processor it is
made on. The other options leave out every optional engine whose library
happens to be installed.

:src:`tasks/fio/install` writes the commit to ``~/.local/lib/fio/version``.
Beside it, the task writes ``url``: the address of the commit on the first
remote of the tree that contains the commit and has an ``https`` address.
The disk's task writes the same two files in the disk. As a job starts,
the machine that runs it writes the build of its fio and of its
:cmd:`nvme` to ``machine/tools`` of the job's directory. That build
is the commit of an install, a path of the Nix store or the
distribution's package, and the record names it. :src:`tasks/fio/uninstall`
removes the host's build.

Jobs
====

A job is a file of :src:`tasks/fio/files/jobs`. fio reads the job file
from your checkout, which a guest sees at the same path. No machine is
therefore made for a particular job. The first lines of each job file say
what the job shows.

``atomic-merge``
   Four sequential atomic writes of 16k, submitted in one batch with
   ``io_uring``. The block layer can merge these writes into fewer
   requests for the device.

``atomic-write``
   Two minutes of sequential atomic writes of 16k, submitted 32 to a
   batch, after ten seconds that are not counted. This is the job to
   compare a series with its base. ``atomic-merge`` only shows that
   writes merge.

``atomic-write-max``
   ``atomic-write`` with as many writes in a batch as the largest command
   the device takes: its ``max_hw_sectors_kb`` over 16k, 16 for a device
   of 256 KiB. The writes of a batch merge into one command where the
   kernel merges atomic writes. The job sets ``max_sectors_kb``, the
   largest command the kernel builds, to ``max_hw_sectors_kb``, which a
   device of more than 4 MiB takes beyond the kernel's own limit.

``write-max``
   ``atomic-write-max`` without atomic writes, which both kernels merge
   into commands as large as the series merges atomic ones. Run beside
   ``atomic-write-max``, it tells the cost of merging atomic units from
   the latency of a large command. It is not among the jobs ``fio-jobs``
   runs by default.

``atomic-write-max-nomerge``
   ``atomic-write-max`` with ``queue/nomerges`` at 2, so the block layer
   merges nothing and each write is a command. This is what a device of
   the single atomicity mode gets, where atomic writes never merge: the
   baseline that ``atomic-write-max`` and ``write-max`` are read
   against, on the same kernel. It is not among the jobs ``fio-jobs``
   runs by default.

``atomic-write-libaio``
   ``atomic-write`` through ``libaio``, whose ``io_submit`` of a batch
   the block layer merges as it does ``io_uring``'s.

``atomic-write-pvsync2``
   Two minutes of atomic writes of 16k through ``pwritev2``, one a call,
   from four jobs that each write a quarter of the device. No write
   merges on either kernel, so the job shows what the series costs the
   writes it cannot merge.

``atomic-verify``
   Ten jobs write random 4k blocks of one range with atomic writes, and
   check the crc64 of each block as they read it back. A torn write fails
   the check. The job is `fio's example`_, on the device's first
   256 MiB. fio's check of the seed of each block is off, since the jobs
   overwrite each other's blocks.

``atomic-verify-merge``
   ``atomic-verify`` with sequential writes of 16k, 16 to a batch, which
   the block layer merges into commands of several atomic units. A unit
   torn inside a merged command fails the check.

``atomic-write-depth-1`` to ``atomic-write-depth-16``
   ``atomic-write-max`` from one job to each hardware queue of the
   device, each job on a region of its own, with 1, 2, 4, 8 or 16
   commands of the largest size in flight from each job. The device is
   saturated at the depth where the throughput stops rising. They are
   not among the jobs ``fio-jobs`` runs by default.

``atomic-write-nomerge-depth-1`` to ``atomic-write-nomerge-depth-16``
   The depth jobs with ``queue/nomerges`` at 2: what a device of the
   single atomicity mode writes at each depth, each write a command.

``write-depth-1`` to ``write-depth-16``
   The depth jobs without atomic writes, which both kernels merge. They
   give the throughput of the device at each depth, which the atomic
   writes of the series are read against.

``randwrite-depth-1`` to ``randwrite-depth-64``
   Random writes of the device's indirection unit over the whole device,
   at a depth of 1, 4, 16 or 64, from one job to each hardware queue. A
   smaller write has the device rewrite a whole unit. The device is
   saturated at the depth where the writes a second stop rising. They
   are not among the jobs ``fio-jobs`` runs by default.

``atomic-write-nomerge-512``, ``atomic-write-512``, ``write-512`` and the same of ``4k``
   The three depth jobs of one command in flight with writes of 512
   bytes and of 4 KiB. A command of the largest size takes more of
   them, so a device short of commands a second, and not of bytes,
   gains the most from merging. A command holds no more writes than
   the device's ``max_segments``. The device must take atomic writes
   that small, and writes below its indirection unit have it rewrite a
   whole unit where none merge. They are not among the jobs
   ``fio-jobs`` runs by default.

``write-512-16k``
   ``write-512`` with the block layer's commands capped at 16 KiB, so a
   command holds 32 of the writes. A kernel that merges atomic writes
   up to a unit of 16 KiB builds the same commands from
   ``atomic-write-512``, and this job tells the size of the command
   from the atomic write in what that kernel measures.

``read-depth-1`` to ``read-depth-16`` and ``randread-depth-1`` to ``randread-depth-64``
   The ``write-depth`` and ``randwrite-depth`` jobs with reads, for what
   the device reads at most. A block never written costs the device no
   read of its media, so they are run after a job that wrote the
   device. They are not among the jobs ``fio-jobs`` runs by default.

``precondition``
   One pass of random writes over the whole device with fio's SPRandom.
   The pass leaves the device as hours of random writes would. A drive's
   numbers are taken in that state (`Drive preconditioning`_).

The device is not named in a job file. :src:`start <tasks/fio/start>`
takes it as ``--filename``, fio's own option, and fio applies an option of
its command line to every job of the file. fio expands ``${BATCH}`` of
``atomic-write-max`` from its environment and, in the depth jobs,
``${MQ_QUEUES}`` and ``${REGION}``, the device's hardware queues and the
bytes of the device to each. The device is therefore chosen when the
job runs. A job file that holds the comment ``; queue/nomerges=2`` runs
with that value in the device's ``queue/nomerges``, and any other with
0. A job file that holds ``; queue/max_sectors_kb=16`` likewise runs
with the block layer's commands capped at 16 KiB, and any other with
the device's largest. A job writes to the device and
overwrites what the device holds.

Run a job
=========

:src:`tasks/fio/start` runs a job once, on the machine that the task is
started on and on the kernel that the machine runs. fio's JSON document
goes to the standard output. ``--aux-path``, fio's own option, names the
directory that keeps what the run depended on. In a guest of the fio
family, root runs:

.. code-block:: console
   :caption: guest
   :class: cmd-guest

   $ tasks/fio/start --aux-path ~/linux/build/logs/fio-start/atomic-merge \
       --job tasks/fio/files/jobs/atomic-merge.fio \
       --filename /dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_1

The device is a link of ``/dev/disk/by-id``, which names the same
namespace whatever number the kernel gives it at boot. The device above
is the first namespace of QEMU's NVMe controller, the device of the fio
family's machines. fio gets the kernel's name for the device, such as
``/dev/nvme0n1``. The link of a real drive holds its serial number or its
EUI, and the kernel's name keeps that number out of fio's output and out
of the record.

The task returns when the job is done. It succeeds whenever fio ran, also
when a verify found a torn block. That error is what the job found, and
the record holds it. The task fails when fio could not read the job file,
which leaves no JSON. The task also fails when one of its checks fails
before fio starts. The checks are:

- fio runs on the machine. fio does not run in a guest of a distribution
  other than your host's.
- The device exists.
- The block of an atomic job fits the atomic writes that the device
  takes, between ``atomic_write_unit_min_bytes`` and
  ``atomic_write_unit_max_bytes`` of its ``queue/``. Without this check,
  fio would only fail with ``EINVAL``.

A check that fails says why on the standard error.

:src:`tasks/fio/record` writes a record only of a run that ran as a unit
(:ref:`tasks-run`). Give ``tasks/systemd/run`` the directory that
``--aux-path`` names as its ``--directory``. The unit's files and the
task's files are then in one directory. The ``fio-sample`` workflow runs
this command line, on this host as you, or as root on the node of a
machine (:ref:`engines-dagu-nodes`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/systemd/run \
       --directory ~/linux/build/logs/fio-start/atomic-write \
       --property=IOAccounting=yes --property=MemoryAccounting=yes -- \
       tasks/fio/start \
       --aux-path ~/linux/build/logs/fio-start/atomic-write \
       --job tasks/fio/files/jobs/atomic-write.fio \
       --filename /dev/disk/by-id/nvme-eui.0123456789abcdef

A start is one sample. Its files replace the files of the start before:

.. code-block:: text

   ~/linux/build/logs/fio-start/atomic-write/
   ├── warm-up      what fio printed of the job's warm-up, where it has one
   ├── stdout       what fio printed of the run, its JSON document
   ├── stderr       its warnings and errors, and the unit's last lines
   ├── environment  FILENAME for the command, and sysfs facts for the job
   ├── before.log   what before did, and after.log what after did
   ├── machine/     the processors and memory of the machine
   ├── device/      the device the job ran on
   ├── stat.before  the device's counters before the job
   ├── stat.after   and after it
   ├── system.before/  /proc/stat and /proc/interrupts before the job
   ├── system.after/   and after it
   └── monitors/    what each monitor of the run wrote

``tasks/systemd/run`` writes ``stdout`` and ``stderr``, and the task
writes the other files. The last lines of ``stderr`` hold fio's exit
status, the kernel that the machine ran and the unit's resource usage.

Before fio starts, :src:`tasks/fio/prepare` keeps the device's
attributes in ``device/``. These are the device's model, firmware,
transport and size, every attribute of its ``queue/`` from sysfs, and for
NVMe what :cmd:`nvme` ``id-ctrl`` and ``id-ns`` print. The script also
writes ``environment``, which holds the variables that the task hands
fio. Two of them are:

- ``FILENAME``, the kernel's name for the device. The task runs fio with
  ``--filename=/dev/NAME``, so fio and the record see no serial number of
  a link of ``/dev/disk/by-id``.
- ``OPTIMAL_IO_SIZE``, the device's ``queue/optimal_io_size`` (falling
  back to ``queue/physical_block_size``). ``precondition`` writes in
  blocks of this size.
- ``MAX_HW_SECTORS_BYTES``, the device's ``queue/max_hw_sectors_kb`` in
  bytes.
- ``MQ_QUEUES``, the count of hardware queues under ``mq/``.

After fio ends, :src:`tasks/fio/start` keeps the post-run counters. The task
runs both scripts from your checkout. When the task runs as a unit,
``tasks/systemd/run`` writes fio's output to ``stdout`` and ``stderr`` as
fio prints it. You can follow a run with :cmd:`tail` from the host or
from the guest.

Record
======

:src:`tasks/fio/record` writes the sample that the job left as a
:term:`record <Record>` of the build that ran it, with kresults'
:cmd:`krecord` ``sample``. ``--unit`` names the directory of the run. The
task refuses a run whose kernel is not the kernel that the tree built. It
also refuses a directory in which fio did not run. A machine has to be
running, since the record names its QEMU. The machine's shape, which
:src:`tasks/qemu-system/shape` prints, keeps apart the samples of two
machines made of different files, such as one machine with a drop-in and one
without. A sample of this host names neither a QEMU nor a shape, and takes
``--machine .host --shape ''``:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/shape --family fio --method disk --drop-in /dev/null
   shape=HEX
   $ tasks/fio/record --directory ~/linux \
       --unit ~/linux/build/logs/fio-start/atomic-merge \
       --machine fio-atomic-series \
       --job tasks/fio/files/jobs/atomic-merge.fio --shape HEX
   $ tasks/fio/record --directory ~/linux \
       --unit ~/linux/build/logs/fio-start/atomic-write \
       --machine .host \
       --job tasks/fio/files/jobs/atomic-write.fio --shape ''

The record is named for the device's model:
``fio/qemu-nvme-ctrl/atomic-merge.json`` for QEMU's NVMe controller. The
record of a job on a file is ``fio/file/atomic-merge.json``. Each
sample holds the device as :src:`tasks/krecords/files/device.jq` writes it
from ``device/``. The device's fields are:

- the model, firmware, transport and size;
- the ``queue`` attributes, as the kernel under test shows them;
- the Identify fields that sysfs does not show, such as ``nsfeat``, whose
  bit 6 is the Multiple Atomicity Mode.

None of the fields is a serial number, an NQN or a GUID.

A job that fails is written to the records too, as failed, with fio's exit
status, fio's standard error and no metric. fio prints the error of such a
job before its JSON document. The task therefore keeps the document alone,
as ``fio.json`` in ``build/logs/fio-record/`` of the tree.

The task reads ``fio.json`` with :cmd:`jq` and writes a ``metrics`` file
beside it. The file has one line for each of the metrics below. A line is
tab-separated, and gives the metric's unit and which way is better:

.. code-block:: text

   iops            34133.333333    1/s     higher
   bw              559240533       B/s     higher
   clat_mean       27320.806641    ns      lower
   clat_p99        38144           ns      lower
   write_ios       257             count   lower
   write_merges    0               count   higher
   system_busy     41.52           s       lower
   system_softirq  1.37            s       lower
   interrupts      1907400         count   lower

``iops``, ``bw`` and the two latencies come from fio, for the job's write
direction. The two latencies are the mean of the completion latency and
its 99th percentile. The last field of a line is the way the number
improves, ``higher`` or ``lower``. That field says how to read a
difference between two builds. It says nothing about a single sample.

``write_ios`` and ``write_merges`` come from the device's ``stat`` in
sysfs, which the task reads before and after the job. ``write_ios`` counts
the writes the device completed, and ``write_merges`` the writes the block
layer merged. Under ``atomic-merge``, a change in merging therefore shows
as a change in these two counts. For an NVMe multipath device the task
reads the ``stat`` of the device's one path, where requests merge. A job
that reads has ``read_ios`` and ``read_merges`` in their place.

``system_busy``, ``system_softirq`` and ``interrupts`` are of the whole
system the job ran in, read before and after the job like the device's
``stat``. In a guest that runs the job alone they are the job's:

- ``system_busy`` is the time all processors spent in user, nice,
  system, irq and softirq, from the first line of ``/proc/stat``, and
  ``system_softirq`` the softirq time in it. The unit's own CPU time
  leaves out a completion handled on a processor where no thread of fio
  was running. This one counts it.
- ``interrupts`` is the count of the rows of ``/proc/interrupts`` that
  the device's NVMe controller asked for, one row a queue. A device
  that is no NVMe controller has no such row, and no ``interrupts``.

A kernel without ``CONFIG_IRQ_TIME_ACCOUNTING`` charges time by the
tick, and no tick fires inside an interrupt handler. Its ``/proc/stat``
shows no irq time, and the handlers' time falls to whatever the tick
found after them, idle included. The ``fio`` profile of
:doc:`/tasks/kernel` builds the option, and the workflows that build a
kernel for fio name the profile. With it the kernel times each handler,
and leaves that time out of the run time of the thread it interrupted:
the unit's own CPU time is smaller than on a kernel without it, and the
two do not compare.

.. _fio-profile:

The numbers say how much time a job took and not where.
:src:`tasks/fio/perf` runs the job once more, under :cmd:`perf`
``record``, as root on the machine that the task is started on. perf
samples every processor 99 times a second for as long as fio runs. The
task takes the options of ``start``:

.. code-block:: console
   :class: cmd-guest

   $ tasks/fio/perf --aux-path ~/linux/build/logs/fio-perf/atomic-write \
       --job tasks/fio/files/jobs/atomic-write.fio \
       --filename /dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_1

The task writes ``perf.data`` to the directory that ``--aux-path``
names. Beside ``perf.data`` it writes ``report``, which is what
:cmd:`perf` ``report`` prints of ``perf.data`` on that machine.
``report`` lists the functions that took the most time, each with the
chain of its callers. Each function has three columns, its cycles, its
instructions and its reference cycles, as a share and as a count. A
processor that runs slower takes more seconds for the same instructions,
so two jobs compare by their instructions
(:ref:`requirements-frequency`). Sampling takes time from the job, so
the run has no record.

The ``fio-perf`` workflow starts a machine and runs the task as a unit
on the machine's node (:ref:`engines-dagu-nodes`). The unit's directory
is ``build/logs/fio-perf/JOB/`` of the tree. The workflow then stops the
machine.
``fio-jobs`` runs that workflow for each job on the base's machine and
on the series' machine, after the job's samples, and so do ``prep-fio``
and ``fio-limits``. ``perf=false`` leaves the profiles out. A guest has
:cmd:`perf` from the ``fio`` profile of its disk, or from the system of
the Nix store.

A job file that starts several jobs sets ``group_reporting``, so fio
reports the jobs as one entry. The task reads the first entry.

The record's exit status is fio's own exit status, which the task prints on
its standard error (:ref:`tasks-record`). The record's start time is the
job's start time. Its duration runs to the time fio wrote the document. A
pass means that the job ran to the end, and says nothing about the numbers.
A record's numbers are compared with the numbers of the same job on another
build.

Several samples
===============

One sample is one run of a job, and a number that varies needs several
samples. Four workflows that Dagu runs do the work, and none of them needs
a file changed by hand (:doc:`/engines/dagu`). The first workflow builds
fio from your tree and installs it on your host, for a run there. The
second workflow makes the disk of a distribution for the blktests and fio
families, with fio from the same tree built in the disk. No machine starts
that disk itself. The third workflow makes the machine, from its name and
its family:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-install -- \
       directory=~/fio
   $ dagu --config engines/dagu/config.yaml start blktests-disk -- \
       copy_in=~/blktests fio=~/fio
   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=fio-atomic-series family=fio disk=blktests \
       directory=~/linux

The machines of the family are :src:`fio-*
<tasks/qemu-system/files/families/fio>`. They take the configuration lines
that every suite's machines share (:doc:`/tasks/qemu-system`), and run on
four processors of the host. The fourth workflow starts the machine and
waits for the guest to boot. It then runs the job as a unit on the machine's
node of Dagu's inventory (:ref:`engines-dagu-nodes`) and writes the record
of the run. It does both once for each number of ``samples``. Without
``samples``, it runs the job six times. Without ``device``, the job writes
to the first namespace of QEMU's NVMe controller:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio -- \
       machine=fio-atomic-series directory=~/linux job=atomic-merge \
       shape=HEX 'samples=[1,2,3,4,5]'

On a host booted into the kernel under test, ``machine=.host`` runs the
same loop on the host, with no machine to start and no shape:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio -- \
       machine=.host directory=~/linux job=atomic-write \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       'samples=[1,2,3,4,5,6,7,8,9,10]'

The workflow records each run and returns after the last sample. Its
status is 0 when every run of the job ran, whatever the job found.

.. _fio-series:

Compare a series against its base
=================================

Whether a series changes a number is a question for two kernels on the
same machine: the kernel of the series and the kernel of its base. Make
one machine for each kernel, from the two trees that a ``prep`` run or a
``series`` run built. Both machines share one name, followed by ``-base``
or ``-series``. Give both the same QEMU and the same drop-in, so that only
the kernel differs:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=fio-mam-base family=fio disk=blktests \
       directory=~/base \
       qemu=~/qemu drop_in=tasks/qemu-system/files/drop-ins/20-nvme-mam.conf
   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=fio-mam-series family=fio disk=blktests \
       directory=~/series \
       qemu=~/qemu drop_in=tasks/qemu-system/files/drop-ins/20-nvme-mam.conf
   $ tasks/qemu-system/shape --family fio --method disk \
       --drop-in tasks/qemu-system/files/drop-ins/20-nvme-mam.conf
   shape=HEX

``fio-series`` starts both machines. It runs the job on the base, then on
the series, and so on in turn. Without ``samples``, it runs the job ten
times on each machine. The workflow writes every run to the records and
stops both machines:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-series -- \
       machine=fio-mam series=~/series base=~/base job=atomic-write \
       shape=HEX

The series' page of the site then has a table for the job. The table
shows each metric with the base's samples, the series' samples, and the
change between the two groups of samples.

Comparable samples
------------------

Two runs of the same kernel never give exactly the same metrics. A
difference between the base and the series therefore means something only
when it is larger than the variation between runs of one kernel.
kdevops-ng takes four measures to keep that variation small, or to keep it
from being mistaken for a change:

- The runs take turns. A host warms up, another program wakes, a cache
  fills. When all the base's runs come first, whatever changed in those
  minutes is counted against the series. When the runs take turns, the
  change falls on both kernels.
- QEMU stays on four processors of the host, set by the family's
  :src:`tasks/qemu-system/files/families/fio/fio-.qemu.d/20-cpus.conf`.
  The scheduler then does not move a guest's processors in the middle of
  a sample. On a host laid out otherwise, change the numbers in that
  file. Run nothing else heavy while samples are taken.
- Each kernel gets ten samples. With five samples a kernel, the site can
  tell a clear change from no change. With fewer than five, the site
  gives no verdict.
- The record keeps what the samples depend on. Samples are compared with
  each other only when the machine is the same: its shape, its
  processors and memory, and the device's model, firmware, size and
  Identify fields. The device's ``queue`` attributes are shown and not
  compared. They are the kernel's own view of the device, and a series
  may change them.

A number from QEMU says how the kernel's path behaves, and little about a
device. The namespace is a file, written with ``cache=unsafe``. The counts
are the part to trust on QEMU. ``write_ios`` and ``write_merges`` come out
the same in every run, and show what the series does to the commands a
device receives. Take throughput and latency from a run on the hardware
the series is for.

.. _fio-passthrough:

Pass a device through
---------------------

On the hardware the series is for, both machines take the host's NVMe
controller through VFIO. Root first binds the controller to ``vfio-pci``
(:ref:`requirements-passthrough`). The host keeps its own kernel, and the
guests boot the two kernels under test. ``passthrough`` names the
controller by its PCI address, in place of the MAM drop-in. The device
then reports its own atomic limits. :src:`tasks/qemu-system/passthrough`
first checks what root set up, and says which part is missing. The
emulated controller stays beside the passed-through one, so the job names
the real namespace by its link. The shape takes the drop-in that the
passthrough task writes:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=fio-mam-base family=fio disk=blktests \
       directory=~/base \
       passthrough=0000:41:00.0
   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=fio-mam-series family=fio disk=blktests \
       directory=~/series \
       passthrough=0000:41:00.0
   $ tasks/qemu-system/shape --family fio --method disk \
       --drop-in tasks/qemu-system/files/passthrough.conf
   shape=HEX

A controller goes to one running machine at a time. With ``alone=true``,
``fio-series`` therefore starts each machine for its sample and stops the
machine after it. This costs a boot for each sample, about 9 s. The runs
still take turns:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-series -- \
       machine=fio-mam series=~/series base=~/base job=atomic-write \
       shape=HEX device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       alone=true

.. _fio-preconditioning:

Drive preconditioning
---------------------

A drive's throughput depends on what was written to it before. A new or
discarded drive writes into free blocks. A drive that was written over
many times collects garbage as it writes. ``fio-precondition`` brings the
drive to the second state, with the ``precondition`` job, as a run of its
own. ``fio``, ``fio-series`` and ``fio-host`` take the drive in whatever
state the runs before them left it, so run ``fio-precondition`` first
where the samples are to be of a preconditioned drive:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-precondition -- \
       machine=fio-mam-base directory=~/base \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef

In that job, fio's SPRandom writes the drive's
physical capacity once, at offsets that leave its regions as random writes
leave them at steady state. SPRandom takes the time of one pass. Filling
the drive twice and writing at random until fio's steady state check holds
takes hours. The samples then take turns on the preconditioned drive, so
whatever each sample changes on the drive falls on both kernels alike.

The job takes the drive's over-provisioning ratio as ``spr_op``, which is
0.15 when the vendor gives none. A drive of several terabytes takes more
regions. For a drive whose datasheet says otherwise, make a job of its own
from a copy of :src:`tasks/fio/files/jobs/precondition.fio`. The job
writes for about as long as the drive takes to write its capacity once. A
run of the job that ends in an error stops the workflow.

.. _fio-host:

Kernel on the host
------------------

On the host itself, the kernel under test is installed, and each kernel
needs a reboot, which only root can do. When all the samples of one
kernel are taken first, whatever drifts between the two kernels is
counted for that kernel alone. The boots therefore take turns: a few
samples on the base, a reboot, a few samples on the series, and so on.

A guest's kernel does not boot a host, since a host needs the drivers of
its own hardware. ``kernel-host`` builds a tree with ``make
localmodconfig``. This takes the configuration of the kernel the host
runs, and reduces it to the modules the host has loaded. ``kernel-host``
writes ``build/`` of the tree, in place of the kernel the machines booted,
so it comes after the runs in the machines. Root installs the build, as
:src:`tasks/kernel/install` does, and boots it (:ref:`bare-metal-root`):

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start kernel-host -- \
       directory=~/base

Build both trees this way, and have root install both kernels. On each
boot, ``fio-host`` finds which of the two kernels the host runs, with
:src:`tasks/kernel/booted`. It takes the samples of that tree with
``fio`` and ``machine=.host``, and writes them to the records as the
host's samples, with no shape. It then prints the kernel to boot next:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-host -- \
       base=~/base series=~/series job=atomic-write \
       device=/dev/disk/by-id/nvme-eui.0123456789abcdef \
       'samples=[1,2]'
   booted=base
   next=series

Root then boots the kernel that ``next`` names, and you run the same
command line again, until each kernel has its samples. With two samples on
each boot, five boots of each kernel give each kernel ten samples.
To start each boot from the same state of the drive, run
``fio-precondition`` with ``machine=.host`` before ``fio-host``, which
costs a pass over the drive each time. On a host that runs neither
tree's kernel, the run fails before it takes a sample.

Run on bare metal
-----------------

:ref:`bare-metal-steps` gives every step of the run on the host that has
the drive, in order, from root's setup to the site's page.

.. _fio-monitors:

Watch a run with a monitor
==========================

A :term:`monitor <Monitor>` watches one layer of the kernel while fio
runs. :src:`units/monitors` holds a unit for each:

``nvme_tp_monitor``
   The NVMe commands of the device, by class, with the time each took
   from the block layer's start of the request to its completion.

``iouring_monitor``
   The reads and writes that every process hands io_uring, by opcode,
   with the time from submission to the completion's entry in the ring.

``blktrace``
   What the block layer queued, issued and completed for the device,
   which ``btt`` reduces to the time from queue and from issue to
   completion. The trace of a two-minute run on a fast device takes
   13 GiB of the Linux tree's filesystem until the report is made, and
   the report some minutes.

``nvme_smart_log``
   The device's SMART log, read as the run starts and again once it
   ended. The record holds the log before the run with the device, and
   what the device counted over the run as ``smart_read_bytes``. It
   costs the run nothing: no command of it is counted while fio runs.

The first two are programs of `ebpf-syscall`_ in their summary mode: the
kernel counts, and the monitor writes once as it stops. A machine has
them when its disk was made with the ``ebpf_syscall`` input of
``blktests-disk`` (:doc:`libguestfs`), or when it is a machine of the
Nix store (:doc:`knix`). Its kernel needs the ``fio`` profile
(:doc:`kernel`).

``monitor`` of ``fio-sample`` names the monitors of a run, joined by ``+``:

.. code-block:: console
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start fio-sample -- \
       machine=fio-null directory=~/linux job=randread-depth-64 \
       device=/dev/disk/by-id/nvme-QEMU_NVMe_Ctrl_nvme0_3 \
       shape=HEX monitor=nvme_tp_monitor+iouring_monitor

A sample runs in this order, which the machine's service manager keeps:

#. :src:`tasks/fio/warm-up` runs the job's ``[warm-up]`` section with no
   monitor and writes the runtime environment that the monitor units read.
#. :src:`tasks/systemd/instances` names the monitor units for ``Requires=``
   and ``After=`` on :src:`tasks/systemd/run`, so each monitor starts before
   the run's unit. The two of ebpf-syscall report ready once their programs
   are attached.
#. :src:`tasks/fio/start` runs the job's measured section in the unit of
   :src:`tasks/systemd/run`. A monitor counts this and nothing of the
   warm-up.
#. The monitors stop when the run's unit ends, and :src:`tasks/systemd/run`
   waits until they have written what they counted.

What a monitor wrote is in ``monitors/`` of the run's files. The record
of the run names the monitor among its tools and holds what it counted:
the mean and two percentiles of a latency, as ``nvme_read_lat_p99``,
and for blktrace the mean and the longest, as ``blk_q2c_mean``. A
monitor of ebpf-syscall counts latencies in slots of powers of two, so
a percentile is the upper edge of its slot.

The record also holds the histograms of the two monitors of
ebpf-syscall, for each class of command and each opcode that the run
had, as ``nvme_read_size``:

``latency``
   The slots the percentiles are read from, in nanoseconds.

``size``
   How many requests had each length. A monitor keeps a bounded number
   of lengths, and a class with more gives its sizes by powers of two.

``alignment``
   The largest power of two that divides both a request's first byte
   and its length, as blkalgn reports it. ``start_alignment`` and
   ``length_alignment`` count the two apart.

``alignment_of_BYTES``
   The alignment of the requests of one length, for the eight lengths
   with the most requests.

Cost of a monitor
-----------------

A monitor takes time from every command it counts. ``fio-monitors``
measures how much: it runs a job with no monitor and with each monitor
in turn, ten times by default, in one running machine. The device is a
namespace on QEMU's ``null-co`` driver, which the drop-in
``20-nvme-null.conf`` adds to a machine of the fio family. That driver
answers in QEMU's block layer and keeps nothing, so a command costs the
guest's own path and a monitor's share of it is at its largest:

.. code-block:: console
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start suite-machine -- \
       machine=fio-null family=fio disk=blktests directory=~/linux \
       drop_in=tasks/qemu-system/files/drop-ins/20-nvme-null.conf
   $ tasks/qemu-system/shape --family fio --method disk \
       --drop-in tasks/qemu-system/files/drop-ins/20-nvme-null.conf
   shape=HEX
   $ tasks/qemu-system/start --machine fio-null
   $ dagu --config engines/dagu/config.yaml start fio-monitors -- \
       machine=fio-null directory=~/linux shape=HEX

The runs of one job with different monitors are entries of one record.
On the page of the build, each entry a monitor watched has a table that
sets it against the entry no monitor watched, with the same statistic as
a series against its base (:ref:`fio-series`).

.. _requirements-fio:

Requirements
============

The host needs:

- :cmd:`jq`, for the record;
- :cmd:`make`, a compiler, and the headers of libaio and zlib, to build
  fio from your tree;
- :cmd:`nvme`, to read a device of the host's own.

Debian and Ubuntu install :cmd:`nvme` in ``/usr/sbin``, which has to be on
your ``PATH``. The disk needs what the :doc:`libguestfs` tasks list. The
host's governor has to be ``performance``, or a job's seconds follow the
frequency of its processors (:ref:`requirements-frequency`).

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install jq make gcc libaio-dev zlib1g-dev nvme-cli

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install jq make gcc libaio-devel zlib-ng-compat-devel nvme-cli

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install jq make gcc libaio-dev zlib1g-dev nvme-cli

Device access
-------------

A job on a real NVMe device needs root once. Root gives you the device on
bare metal, and binds its controller to ``vfio-pci`` for the guests
(:ref:`bare-metal-root`).

.. _fio: https://github.com/axboe/fio
.. _kresults: https://github.com/linux-kdevops/kresults
.. _ebpf-syscall: https://github.com/SamsungDS/ebpf-syscall
.. _UAPI.9: https://uapi-group.org/specifications/specs/linux_file_system_hierarchy/
.. _fio's example: https://github.com/axboe/fio/blob/master/examples/atomic-verify.fio
