.. SPDX-License-Identifier: copyleft-next-0.3.1

========
Monitors
========

A :term:`monitor <Monitor>` runs as a `systemd`_ `template unit`_ bound to a
benchmark unit (``%i.service``). It starts before the workload and stops when
the workload ends. When it stops, it writes what it counted under
``${LOG}/monitors/``. The recording :term:`task <Task>` reads those files and
extracts metrics and histograms for the :term:`record <Record>`
(:doc:`/records`).

A :term:`workflow <Workflow>` that supports monitors takes a ``monitor``
input naming one or more templates joined by ``+``.

Available monitors
==================

Kernel memory monitors
----------------------

Suite-independent kernel memory monitors are stored under
:src:`units/monitors` and call :src:`monitors/kmon`. ``kmon`` is a
standard-library `Python`_ :term:`tool <Tool>` that dumps kernel files before
and after a :term:`run <Run>` and computes non-zero deltas for :cmd:`krecord`.
Each dump keeps ``# source:`` lines naming the kernel files it read.

``vmstat``
   Reads ``/proc/vmstat`` for page faults, swap, reclaim, allocation stalls,
   compaction, THP, mTHP and folio split counters.

``mthp_stats``
   Reads per-size mTHP counters under
   ``/sys/kernel/mm/transparent_hugepage/hugepages-*/stats/``.

``buddyinfo``
   Reads ``/proc/buddyinfo`` for free memory bytes, high-order free bytes,
   deltas and a post-run free-block histogram by page order.

``pagetypeinfo``
   Reads ``/proc/pagetypeinfo`` for pageblock counts by migrate type
   (``Unmovable``, ``Movable``, ``Reclaimable``, ``HighAtomic``, ``CMA``,
   ``Isolate``).

``procstat``
   Reads ``/proc/stat`` and ``/proc/interrupts`` for CPU busy, softirq,
   iowait, irq, steal time and per-controller interrupt deltas.

``blockstat``
   Reads ``/sys/class/block/DISK/stat`` for block device read/write I/O
   counts, merges and byte deltas (skipped when no block device is named).

eBPF monitors
-------------

The `eBPF`_ monitors come from `ebpf-syscall`_ and are built by
:src:`tasks/knix/build/ebpf-syscall`. All monitor units live under
:src:`units/monitors` and are shared by :term:`guests <Guest>` and bare metal
without :cmd:`sudo`.

``syscall_monitor``
   In summary mode, counts calls, errors and mean latency for every Linux
   system call. For storage, memory and process system calls, it also records
   latency percentiles, requested and returned bytes, offset and size
   alignment histograms, and flag or advice counts for ``open`` (access mode,
   ``O_DIRECT`` versus buffered, ``O_SYNC``, ``O_CREAT``, ``O_TRUNC``,
   ``O_APPEND``, ``O_CLOEXEC``), ``mmap`` (``MAP_SHARED``, ``MAP_PRIVATE``,
   ``MAP_ANONYMOUS`` versus file-backed, ``MAP_POPULATE``, ``MAP_HUGETLB``,
   ``PROT_*``), ``madvise``, ``fadvise64``, ``fallocate``, ``preadv2`` and
   ``pwritev2`` (``RWF_HIPRI``, ``RWF_DSYNC``, ``RWF_SYNC``, ``RWF_NOWAIT``,
   ``RWF_APPEND``, ``RWF_NOAPPEND``, ``RWF_ATOMIC``, ``RWF_DONTCACHE``),
   ``io_uring_setup`` (``IORING_SETUP_*``) and ``io_uring_enter``
   (``IORING_ENTER_*``).

``mmap_readamp``
   Counts `page cache`_ fills and folio orders at the runtime base page size
   (``pgcache_folio_size`` histogram).

``iouring_monitor``
   Counts `io_uring`_ read and write latencies, request sizes and alignment.

``nvme_tp_monitor``
   Counts `NVMe`_ driver tracepoint latencies, request sizes and alignment on
   the block device under test.

Kernel tracing monitors
-----------------------

These monitors use kernel tracing interfaces rather than eBPF.

``blktrace``
   Traces block layer tracepoints through ``debugfs`` with `blktrace`_ and
   ``blkparse``, and reduces them with ``btt`` into block layer stage
   latencies (``Q2G``, ``G2I``, ``I2D``, ``D2C`` and ``Q2C``) in guests.
   ``blktrace_align.py`` in `ebpf-syscall`_ reads the same binary stream when
   byte alignment and size histograms are needed.

Hardware PMU monitors
---------------------

These monitors read hardware performance monitoring unit counters.

``perf_stat``
   Attaches `perf`_ ``stat`` to the run's cgroup and records CPU cycles,
   retired instructions, IPC, L1 data and instruction caches, LLC, dTLB and
   iTLB, branch misses, and any L2/L3 cache, L2 TLB and page-table walk events
   exported by the host PMU under ``/sys/bus/event_source/devices/*/events/``.

Device monitors
---------------

These monitors query the storage device directly before and after a run.

``nvme_smart_log``
   Reads the NVMe SMART log before and after the run for host read/write
   commands, bytes and temperature.

Cgroup scoping
==============

``syscall_monitor``, ``mmap_readamp`` and ``iouring_monitor`` take
``--cgroup PATH`` and filter events with
``bpf_get_current_ancestor_cgroup_id()`` at the directory's depth below the
`cgroups v2`_ root. ``perf_stat`` passes ``--cgroup`` to ``perf stat`` with
the path relative to ``/sys/fs/cgroup``. Passing a leaf service cgroup or a
parent systemd slice matches every process inside that cgroup or slice and
excludes other :term:`host <Host>` activity.

- For :doc:`/tasks/kvcache`, :src:`tasks/kvcache/prepare` exports the vLLM
  server's ``ControlGroup`` (``vllm@CONFIG.service``) as ``CGROUP``.
- For :doc:`/tasks/fio`, :src:`tasks/fio/warm-up` starts a transient
  ``fio.slice`` and exports its ``ControlGroup`` as ``CGROUP``. The
  ``fio-sample`` workflow runs ``fio-start-JOB.service`` in
  ``Slice=fio.slice``, while the monitors stay outside that slice.

.. _monitors-bare-metal:

Bare-metal setup
================

In a guest, root's service manager runs the monitors with ambient
capabilities. On bare metal, a :term:`developer <Developer>` runs the
monitors under their own service manager, which grants no kernel capability
to a unit. Binaries install under ``~/.local/`` following the UAPI
`Linux File System Hierarchy`_, and root grants only the minimal file
capabilities needed on those binaries once.

Install the build prerequisites:

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :caption: host
         :class: cmd-host

         $ sudo apt install make gcc python3 libcap2-bin

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install make gcc python3 libcap

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install make gcc python3 libcap2-bin

   .. tab-item:: Nix
      :sync: nix

      Install ``kmon``, ``kmon-pagetypeinfo`` and the shared units into your
      profile, or build them with ``make`` below when granting file
      capabilities (the Nix store is read-only):

      .. code-block:: console
         :class: cmd-host

         $ nix profile add .#monitors
         $ tasks/knix/build/ebpf-syscall

Build and install ``kmon``, ``kmon-pagetypeinfo``, the shared units, the eBPF
monitors, ``nvme`` (when ``nvme_smart_log`` is used), ``dmidecode`` (for
rootless DIMM memory facts), ``perf`` (when ``perf_stat`` is used), and
``lspci`` (for rootless PCIe MPS and MRRS capabilities) under ``~/.local/``,
and preview the capability commands:

.. code-block:: console
   :class: cmd-host

   $ make --directory=monitors install
   $ make --directory=monitors install-ebpf
   $ make --directory=monitors install-nvme
   $ make --directory=monitors install-dmidecode
   $ make --directory=monitors install-perf
   $ make --directory=monitors install-lspci
   $ make --directory=monitors --dry-run install-caps

Grant file capabilities once as root:

.. code-block:: console
   :class: cmd-host

   $ sudo make --directory=monitors install-caps

Reload the user service manager:

.. code-block:: console
   :class: cmd-host

   $ systemctl --user daemon-reload

.. note::

   ``/proc/pagetypeinfo`` is mode ``0400 root:root``, and Linux ignores file
   capabilities on scripts. ``kmon-pagetypeinfo``
   (:src:`monitors/kmon-pagetypeinfo.c`) is a small binary that opens only
   ``/proc/pagetypeinfo``. Granting it ``cap_dac_read_search`` avoids granting
   capabilities to ``python3``. The kernel clears file capabilities if a binary
   is overwritten.

``install-ebpf``, ``install-nvme``, ``install-dmidecode``, ``install-perf``
and ``install-lspci`` place capability-bearing copies under
``~/.local/lib/TOOL/bin/`` with symlinks in ``~/.local/bin/`` and write a
``version`` file beside ``bin/`` so :src:`tasks/krecords/files/tools` records
each tool's build provenance.

Verify the installation without :cmd:`sudo`:

.. code-block:: console
   :class: cmd-host

   $ kmon pagetypeinfo dump | head --lines=5
   $ syscall_monitor --version
   $ mmap_readamp --version
   $ iouring_monitor --version
   $ nvme_tp_monitor --version
   $ nvme --version
   $ dmidecode --type memory | head --lines=5
   $ perf --version
   $ lspci --version

To remove the installed binaries, units and symlinks:

.. code-block:: console
   :class: cmd-host

   $ make --directory=monitors uninstall
   $ systemctl --user daemon-reload

Full-fidelity capture and replay
================================

The summary monitors above aggregate in the kernel for low-overhead metrics and
histograms. Four companion capture units record full per-event JSONL streams
under ``${LOG}/captures/`` so a workload can be replayed later without its
original application or GPU:

- ``syscall_capture`` (:src:`units/monitors/syscall_capture@.service`): runs
  ``syscall_monitor`` without ``--summary`` to write ``syscall.jsonl``
  (schema ``syscall-capture-v2``).
- ``nvme_tp_capture`` (:src:`units/monitors/nvme_tp_capture@.service`): runs
  ``nvme_tp_monitor`` without ``--summary`` to write ``nvme_tp.jsonl`` when
  ``%t/%i/disk`` is set.
- ``iouring_capture`` (:src:`units/monitors/iouring_capture@.service`): runs
  ``iouring_monitor`` without ``--summary`` to write ``iouring.jsonl``.
- ``nvme_uring_cmd_capture``
  (:src:`units/monitors/nvme_uring_cmd_capture@.service`): runs
  ``nvme_uring_cmd_monitor`` to write ``nvme_uring_cmd.jsonl``.

Enable capture units through the same ``monitor`` parameter as any other unit
(for example ``monitor="syscall_capture+nvme_tp_capture"``). Because they write
under ``${LOG}/captures/``, summary extractors ignore them.

Three tasks under :src:`tasks/replay` replay and verify captures on any machine
without a GPU:

- :src:`tasks/replay/syscall` replays ``syscall.jsonl`` with
  ``syscall_replayer`` (also exposed as the ``syscall-replay`` Dagu workflow).
- :src:`tasks/replay/iolog` converts ``nvme_tp.jsonl`` into a certified fio v3
  replay bundle with ``kvio iolog`` and checks it with ``kvio fio-certify``.
- :src:`tasks/replay/compare` compares an original ``nvme_tp.jsonl`` capture
  against a replay capture with ``kvio compare``.

.. _blktrace: https://git.kernel.dk/cgit/blktrace/
.. _cgroups v2: https://docs.kernel.org/admin-guide/cgroup-v2.html
.. _eBPF: https://ebpf.io
.. _ebpf-syscall: https://github.com/SamsungDS/ebpf-syscall
.. _io_uring: https://man7.org/linux/man-pages/man7/io_uring.7.html
.. _Linux File System Hierarchy: https://uapi-group.org/specifications/specs/linux_file_system_hierarchy/
.. _NVMe: https://docs.kernel.org/nvme/index.html
.. _page cache: https://docs.kernel.org/mm/page_cache.html
.. _perf: https://perfwiki.wiki.kernel.org/
.. _Python: https://www.python.org
.. _systemd: https://systemd.io
.. _template unit: https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html#Description
