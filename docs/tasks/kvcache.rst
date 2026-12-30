.. SPDX-License-Identifier: copyleft-next-0.3.1

=======
kvcache
=======

``kvcache-bench`` (:src:`vendor/knix/pkgs/kvcache-bench/kvcache-bench.py`)
replays recorded sessions of coding agents against a `vLLM`_ server and
measures how fast the server answers. A session is one recorded conversation
of an agent, from the `lmcache-agentic-traces`_ dataset. A turn is one request
of the session and the server's answer. The prompt of each turn begins with
most of the turn before it, and that shared beginning is the prefix. The server
keeps the keys and values that the model computed for a prefix in its KV cache,
and answers a turn faster while the KV cache still holds the turn's prefix.

The :term:`tasks <Task>` of :src:`tasks/kvcache` run one replay and write a
:term:`record <Record>` of its metrics. The tasks of :src:`tasks/vllm` install
and stop the server.

The replay runs on a :term:`host <Host>` with an NVIDIA GPU, on the kernel
that the host runs. Only a host with `Nix`_ runs these tasks. Nix builds vLLM,
`LMCache`_ and ``kvcache-bench``, which knix ships. The host provides only the
GPU's driver.

Inference phases and KV-cache offload
=====================================

Every turn in vLLM passes through three phases:

``queue``
   Time the turn waits in vLLM's scheduler before execution starts
   (``server_queue_mean``).

``prefill``
   Forward pass over the input prompt tokens to produce the first output token
   (``server_prefill_mean``). Queue time plus prefill time makes up time to
   first token (``ttft_*``, ``server_ttft_mean``). When a prompt's prefix is
   already in GPU memory, vLLM reuses its KV tensors and prefills only the
   uncached suffix (``prefix_cache_hit_ratio``).

``decode``
   Autoregressive generation of output tokens one by one, up to
   ``KVBENCH_MAX_TOKENS`` (``server_decode_mean``).

LMCache arranges KV storage in three tiers: GPU memory (vLLM's prefix cache),
host memory (L1, used by ``lmcache`` and ``lmcache-fs``), and a filesystem
directory ``l2`` on a block device (L2, used by ``lmcache-fs``). LMCache groups
consecutive tokens into fixed-size KV-cache chunks (256 tokens by default). A
chunk's size in bytes depends on the model's layers, KV heads, head dimension
and element size: for ``Qwen/Qwen3-14B`` (40 layers, 2 K/V tensors, 8 KV heads,
128 head dimension, 2 B BF16, or 160 KiB per token), one 256-token chunk is
40 MiB.

Storage I/O under ``lmcache-fs`` happens around ``prefill``:

Retrieve (SSD read)
   Runs at the start of ``prefill``, on the critical path of time to first
   token. After a turn leaves ``queue``, vLLM checks GPU memory first. For any
   chunk that missed GPU memory (for example after eviction under high
   concurrency), LMCache checks host memory (L1) and then reads the chunk file
   from ``l2`` (L2) into host memory and GPU memory so the GPU skips
   recomputing those tokens. When the active working set fits in GPU memory,
   ``lmcache_hit_ratio`` stays at 0 and ``l2`` sees no read-back.

Offload (SSD write)
   Runs after ``prefill`` computes new KV chunks (and when ``decode`` completes
   a new full chunk if decode caching is enabled). LMCache copies the chunks
   from GPU memory to host memory (L1), and background writer threads flush
   each chunk to ``l2`` as a temporary ``O_DIRECT`` file and atomically rename
   it into place by content hash. Offload runs asynchronously while the GPU
   moves on to ``decode``; writes do not stall a turn's decode directly, but
   they still consume host CPU, PCIe and NVMe bandwidth.

Install vLLM and kvcache-bench
==============================

The ``kvcache-install`` :term:`workflow <Workflow>` builds vLLM and
``kvcache-bench`` for the GPU of the host and installs them for you alone. It
takes two inputs:

``cuda_capabilities``
   The `compute capability`_ of the GPU, as NVIDIA lists it for each GPU.
   nixpkgs names this setting ``cudaCapabilities``.

``cuda_version``
   The `CUDA`_ release of the host's driver, which ``nvidia-smi`` prints as
   "CUDA Version". nixpkgs names this setting ``cudaVersion``.

Without the two inputs, the workflow builds vLLM without CUDA, to run on the
processors. For a `DGX Spark`_:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start kvcache-install -- \
       cuda_capabilities=12.1 cuda_version=13.0

The workflow runs these tasks:

- :src:`tasks/knix/build/kvcache-bench` and :src:`tasks/kvcache/install`
  build ``kvcache-bench`` and link it from ``~/.local/bin``. The shell of
  :src:`tasks/nix/develop` leaves that directory out of its ``PATH``. The
  shell provides its own ``kvcache-bench``.
- :src:`tasks/knix/build/ebpf-syscall` builds the :term:`monitors <Monitor>`
  of `ebpf-syscall`_, which ``~/.local/state/knix/build/ebpf-syscall`` then
  names.
- :src:`tasks/knix/build/vllm` builds vLLM with LMCache and with the systemd
  units that run vLLM as a server. No binary cache of Nix has `PyTorch`_ with
  CUDA. The first build therefore compiles PyTorch, and takes more than an
  hour.
- :src:`tasks/vllm/install` links vLLM's systemd units into your service
  manager. The units run ``vllm`` by its path in the Nix store, so ``vllm``
  does not have to be on your ``PATH``. :src:`tasks/vllm/config` writes each
  server configuration to ``~/.config/vllm`` (:ref:`kvcache-configurations`).

The two build tasks link their builds from ``~/.local/state/knix/build``.
These links keep the store's garbage collection from removing the builds.
:src:`tasks/kvcache/uninstall` and :src:`tasks/vllm/uninstall` remove what
the two install tasks wrote. ``~/.config/vllm/host.yaml`` is yours, and it
stays.

Nix builds every CUDA library with the release that ``cuda_version`` names.
A driver refuses GPU code that a newer CUDA release compiled. A server built
with a
newer release starts, then fails on its first request. NVIDIA's release notes
say which driver branch each CUDA release needs, and which driver a DGX Spark
runs. The replay has run on one host:

.. list-table::
   :header-rows: 1

   * - Host
     - System
     - Driver
     - CUDA
     - Capability
   * - DGX Spark
     - DGX OS 7
     - 580.126.09
     - 13.0
     - 12.1

.. _kvcache-configurations:

Server configurations
=====================

A server configuration is a file of :src:`tasks/vllm/files/configs`, which
``vllm serve`` reads as its ``--config``. It holds the arguments of
``vllm serve``: the model and the cache settings. A workflow names a server
configuration by its file's name without ``.yaml``.

``prefix``
   vLLM with its own prefix cache: the KV cache, which is stored in the GPU's
   memory. This is the server configuration to compare ``lmcache`` with.

``lmcache``
   ``prefix`` with LMCache as vLLM's KV connector. LMCache runs a server of
   its own, which stores the KV cache that vLLM computed in 32 GiB of the
   host's memory. When a later request has the same prefix, LMCache returns
   that KV cache to vLLM.

``lmcache-fs``
   ``lmcache`` with 4 GiB of host memory and a second tier of files under
   ``l2`` of the server's cache directory, opened with ``O_DIRECT``. A
   replay under ``lmcache-fs`` exercises the block device under ``l2`` and
   records its device facts and counters.

A host may need arguments of ``vllm serve`` that no other host needs. On a
DGX Spark, the GPU and the processors share one memory, and vLLM's default
takes 90% of it. Write such arguments once in ``~/.config/vllm/host.yaml``:

.. code-block:: yaml
   :caption: ~/.config/vllm/host.yaml

   gpu-memory-utilization: 0.3

:src:`tasks/vllm/config` writes ``~/.config/vllm/NAME.yaml`` as the lines of
the server configuration followed by the lines of ``host.yaml``. Run
``kvcache-install`` or :src:`tasks/vllm/config` again after you change
``host.yaml`` or a file of :src:`tasks/vllm/files/configs`. The record keeps
the file that the server read (:doc:`/records`).

.. note::

   The ``model`` workflow parameter (and ``--model`` on
   :src:`tasks/vllm/config`) replaces only the ``model`` field. Because the
   configuration files fix ``max-model-len: 131072`` and ``hf-overrides`` to
   Qwen3 YaRN scaling (``original_max_position_embeddings: 32768``,
   ``factor: 4.0``, ``rope_theta: 1000000``), ``model`` supports only the
   Qwen3 dense models that share those RoPE parameters (``Qwen/Qwen3-0.6B``,
   ``Qwen/Qwen3-1.7B``, ``Qwen/Qwen3-4B``, ``Qwen/Qwen3-8B``,
   ``Qwen/Qwen3-14B``, ``Qwen/Qwen3-32B``). Native long-context releases
   (such as ``Qwen/Qwen3-4B-Instruct-2507``) and other model families use
   different ``rope_theta`` or native context settings, so reusing these
   overrides corrupts RoPE scaling or fails vLLM validation. Add a dedicated
   configuration file under :src:`tasks/vllm/files/configs` for them.

The server listens on port 8200 of ``127.0.0.1``. Both server configurations
use that port, so only one server runs at a time. On its first start, a server
downloads its model to ``~/.cache/vllm``.

Distribution kernel
===================

A record names the kernel that ran by a commit of a Linux
:term:`tree <Tree>` and a ``.config``. The tasks of :doc:`kernel` build that
kernel from the tree. A host with a GPU often stays on the kernel that its
:term:`distribution <Distribution>` built, because the vendor ships the GPU's
driver for that kernel alone. On such a host, the tasks take a tree from which
no kernel was built. The tree holds four things:

- The kernel's source, checked out at the commit that the distribution built.
- ``build/.config``, a copy of the running kernel's
  :term:`configuration <Configuration>`. The distribution installs it as
  ``/boot/config-RELEASE``.
- ``build/.config.name``, a name for that kernel configuration.
- ``build/include/config/kernel.release``, the release of the running
  kernel, as ``uname --kernel-release`` prints it. A build writes this file,
  and :src:`tasks/kvcache/record` refuses a run on a kernel of another
  release.

No task checks that the tree is at the commit the distribution built, or
that ``build/.config`` is the running kernel's. Check out the tag of the
installed package and copy the configuration yourself.

DGX OS 7 runs Ubuntu's ``linux-nvidia-6.17`` kernel.
``/proc/version_signature`` names the version of the installed package,
``6.17.0-1008.8`` here. Ubuntu tags the commit it built that package from as
``Ubuntu-nvidia-6.17-6.17.0-1008.8``. A record names a commit by its distance
from a release of Linux, so the tree needs mainline's history as well.
Ubuntu's repository returns an error to a fetch that names what the tree
already has. The ``fetch.negotiationAlgorithm=noop`` setting keeps the fetch
from naming it:

.. code-block:: console
   :class: cmd-host

   $ git clone \
       https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git \
       ~/linux-nvidia
   $ git -C ~/linux-nvidia -c fetch.negotiationAlgorithm=noop fetch --no-tags \
       https://git.launchpad.net/~canonical-kernel/ubuntu/+source/linux-nvidia/+git/noble \
       tag Ubuntu-nvidia-6.17-6.17.0-1008.8
   $ git -C ~/linux-nvidia checkout Ubuntu-nvidia-6.17-6.17.0-1008.8
   $ mkdir --parents --verbose ~/linux-nvidia/build/include/config
   $ cp --verbose /boot/config-6.17.0-1008-nvidia ~/linux-nvidia/build/.config

.. code-block:: text
   :caption: ~/linux-nvidia/build/include/config/kernel.release

   6.17.0-1008-nvidia

.. code-block:: text
   :caption: ~/linux-nvidia/build/.config.name

   dgx-os

Run a replay
============

The ``kvcache`` workflow replays one preset under each server configuration
and writes one record for each replay. A preset names the sessions to replay
and their timing (:ref:`kvcache-presets`). ``machine`` is ``.host`` for a
replay on the host, and ``directory`` is the tree of the running kernel:

.. code-block:: console
   :class: cmd-host

   $ dagu --config engines/dagu/config.yaml start kvcache -- \
       machine=.host directory=~/linux-nvidia preset=swebench-realistic \
       'configs=["prefix","lmcache"]' 'samples=[1]' records_commit=true

For each server configuration, the workflow runs five steps:

#. :src:`tasks/vllm/stop` stops the server. The next step then starts a
   server whose KV cache is empty.
#. :src:`tasks/vllm/start` starts the server and waits until it answers.
#. :src:`tasks/kvcache/prepare` writes to
   ``build/logs/kvcache-start/CONFIG/PRESET/`` of the tree the host's
   processors and memory, any device under the cache, and the builds of
   ``vllm`` and ``kvcache-bench``.
#. :src:`tasks/kvcache/start`, run in a unit of :src:`tasks/systemd/run`,
   replays ``kvcache-bench`` and keeps the replay's metrics and the resource
   usage of the replay's unit and of the server's unit.
#. :src:`tasks/kvcache/record` writes the record with :cmd:`krecord`, as
   ``kvcache-bench/CONFIG/PRESET.json`` under the commit of the tree.

The workflow stops the server when a replay ends.

Monitors
--------

The ``monitor`` input of ``kvcache`` and ``kvcache-sample`` names the monitors
that watch each replay, joined by ``+`` (:doc:`/monitors`).
``syscall_monitor``, ``mmap_readamp`` and ``iouring_monitor`` attach to
``vllm@CONFIG.service``. ``nvme_tp_monitor`` and ``nvme_smart_log`` watch the
device under ``l2`` and are skipped on ``prefix`` and ``lmcache``.
``nvidia-smi-dmon`` starts with every replay.

Complete the one-time capability setup on the host
(:ref:`monitors-bare-metal`). Then link :src:`monitors/kmon` and the monitor
units with :src:`tasks/kvcache/install`, and run the workflow with ``monitor``
across all three server configurations:

.. code-block:: console
   :class: cmd-host

   $ tasks/kvcache/install
   $ systemctl --user daemon-reload
   $ MONITORS="vmstat+mthp_stats+buddyinfo+pagetypeinfo+\
   syscall_monitor+mmap_readamp+iouring_monitor+\
   nvme_tp_monitor+nvme_smart_log"
   $ dagu --config engines/dagu/config.yaml start kvcache -- \
       machine=.host directory=~/linux-nvidia preset=swebench-realistic \
       'configs=["prefix","lmcache","lmcache-fs"]' \
       monitor="$MONITORS" 'samples=[1]' records_commit=true

``samples`` is a list with one number for each pass over the server
configurations. The numbers only tell the passes apart: ``[1,2,3]`` runs three
passes. A pass runs every server configuration once before the next pass
starts, so the samples of one server configuration are spread over the run.
With ``records_commit=true``, the workflow commits the records as it ends
(:doc:`krecords`).

.. _kvcache-presets:

Presets
-------

The ``-realistic`` presets wait between two turns as long as the recorded
agent did, and the ``-burst`` presets do not wait:

``swebench-realistic``, ``swebench-burst``
   Code repair sessions.

``gaia-realistic``, ``gaia-burst``
   Research sessions.

``wildclaw-heavy``
   Sessions with tool calls and long contexts, with the recorded waits.

``mixed-realistic``, ``max-pressure``
   Sessions of every kind. ``mixed-realistic`` waits as recorded, and
   ``max-pressure`` does not wait.

``kvcache-bench`` reads how much to replay, and where LMCache's server
publishes its counters, from four variables of its own. They are inputs of
the ``kvcache`` workflow under the same names:

``KVBENCH_SESSIONS``
   How many sessions it replays. The workflow's default is 8.

``KVBENCH_WORKERS``
   How many sessions it replays at a time. The workflow's default is 2.

``KVBENCH_MAX_TOKENS``
   The most tokens it asks of a turn. The workflow's default is 256.

``KVBENCH_CACHE_ENDPOINT``
   The address of LMCache's server, which ``kvcache-bench`` reads the
   counters of. The workflow's default is ``http://127.0.0.1:8201``, the
   port in the ``lmcache`` server configuration. Under ``prefix`` no server
   listens there, and the record has no counter of LMCache.

A record names the first three values. :src:`tasks/kvcache/start` run by
hand takes all four from your environment, and ``kvcache-bench`` uses its
own defaults for those you leave unset.

Watch a replay
==============

A replay of ``swebench-realistic`` takes about an hour for each server
configuration. These commands show what the machine does meanwhile, and
none of them changes the record.

The units of the replay, and the server's log:

.. code-block:: console
   :class: cmd-host

   $ systemctl --user list-units 'kvcache-start-*' 'vllm*' 'nvidia-smi-dmon@*'
   $ journalctl --user --follow --unit 'vllm@*'

The GPU, with the memory of each process that uses it. ``nvtop`` needs no
installation with Nix:

.. code-block:: console
   :class: cmd-host

   $ nix run nixpkgs#nvtopPackages.nvidia

The line a second that the record's GPU metrics are made from
(:ref:`kvcache-metrics`):

.. code-block:: console
   :class: cmd-host

   $ tail --follow "$XDG_RUNTIME_DIR"/nvidia-smi-dmon@kvcache-start-*

The processors, the memory, the disks and the processes, with ``btop``.
Its build in nixpkgs also shows the GPU where it finds the driver's
``libnvidia-ml.so.1``, which no package of Nix holds. Give it a directory
with a link to the distribution's library and nothing else, so that it
loads no other library of the distribution. On an arm64 host with Ubuntu:

.. code-block:: console
   :class: cmd-host

   $ mkdir --parents ~/.local/lib/nvml
   $ ln --symbolic /usr/lib/aarch64-linux-gnu/libnvidia-ml.so.1 ~/.local/lib/nvml/
   $ LD_LIBRARY_PATH=~/.local/lib/nvml nix run nixpkgs#btop

.. _kvcache-metrics:

Metrics
=======

A record holds these metrics of a replay:

.. list-table::
   :header-rows: 1

   * - Metric
     - Meaning
   * - ``ttft_p50``, ``ttft_p95``, ``ttft_p99``
     - Seconds from a request to the first token of its answer, at the
       median, the 95th percentile and the 99th percentile.
   * - ``latency_p50``, ``latency_p95``
     - Seconds from a request to the end of its answer, at the median and
       the 95th percentile.
   * - ``turns_completed``
     - Turns that the server answered.
   * - ``sessions_failed``
     - Sessions that did not reach their recorded end.
   * - ``completion_tokens_rate``
     - Tokens that the server wrote for each second of the replay.
   * - ``prefix_cache_hit_ratio``
     - Share of the prompt tokens that vLLM answered from its prefix cache.
   * - ``server_queue_mean``, ``server_prefill_mean``,
       ``server_decode_mean``, ``server_ttft_mean``
     - Seconds that a request waited, that vLLM computed its prompt, that
       vLLM wrote its answer, and until its first token, as vLLM's own
       histograms count them: the mean over the requests of the replay.
   * - ``lmcache_hit_ratio``
     - Share of the tokens vLLM asked LMCache for that LMCache had.
   * - ``lmcache_l1_evicted``
     - Entries that LMCache dropped from the host's memory.
   * - ``lmcache_l2_store_completed``, ``lmcache_l2_load_completed``
     - Writes to and reads from LMCache's second tier that ended.
   * - ``gpu_utilization_mean``, ``gpu_utilization_peak``
     - Percent of each second that the GPU computed, as
       ``nvidia-smi dmon`` samples it once a second during the replay.
   * - ``gpu_power_mean``, ``gpu_power_peak``
     - Watts that the GPU drew.
   * - ``gpu_energy``, ``completion_tokens_per_joule``
     - Joules that the GPU took over the replay, as the sum of the watts
       of each second, and the tokens that the server wrote for each.
   * - ``gpu_temperature_peak``
     - The GPU's highest temperature, in degrees Celsius.
   * - ``gpu_clock_mean``, ``gpu_clock_min``
     - The GPU's processor clock, in MHz. A low minimum shows a GPU that
       was slowed.
   * - ``gpu_power_violation_peak``, ``gpu_thermal_violation_peak``
     - The most that the driver held the GPU back for its power, as a
       percentage of a second, and whether it did for its temperature.
   * - ``server_gpu_memory``
     - Bytes of GPU memory that the server's processes held as the replay
       ended. The memory of the server's unit does not count them, also
       where the GPU and the processors share one memory.
   * - ``device_read_ios``, ``device_read_bytes``, ``device_write_ios``,
       ``device_write_bytes``
     - Reads and writes that the device of the server's cache completed
       during the replay, for every process of the machine. Only a server
       configuration with a cache on a device has them.

``nvidia-smi dmon`` runs as a unit of its own,
:src:`nvidia-smi-dmon@.service <tasks/kvcache/files/nvidia-smi-dmon@.service>`,
which systemd starts with the replay and stops with it.
:src:`tasks/kvcache/install` links the unit into your service manager.

A metric is absent where its source gave no number: a counter of LMCache
under ``prefix``, or a column that the GPU does not report. The record's
machine also names the GPU, its driver and the CUDA release of the driver.

A record also holds the resource usage of two systemd units: the replay's
unit, which is the client, and the server's unit. The kernel counts the
usage in each unit's cgroup, as processor time, memory and I/O
(:ref:`requirements-io`). The usage of the server's unit covers the time
from the server's start to the end of the replay. For ``lmcache``, the
server's unit also runs LMCache's server.

A session ends early when its prompt grows beyond the context length of the
model. The server configurations serve ``Qwen/Qwen3-14B`` with a context of
131072 tokens (YaRN scaling). The server refuses that turn with HTTP
status 400, and ``kvcache-bench`` counts the session in ``sessions_failed``.
The replay still succeeds.

Requirements
============

The host needs:

- Nix, with the :cmd:`nix` command and flakes enabled
  (:doc:`/getting-started/requirements`).
- The NVIDIA driver, as the host's vendor installs it, with its
  ``nvidia-smi`` in ``/usr/bin``. Nix provides none: an ``nvidia-smi``
  talks only to the driver of its own version. DGX OS installs it. On
  Ubuntu it is in the ``nvidia-utils`` package of the driver's branch,
  which you install with :cmd:`apt` as root.
- The driver's libraries at ``/run/opengl-driver/lib``.
- :cmd:`jq` and ``krecord``, for the record (:doc:`/records`).
- ``kvcache-bench`` on your ``PATH``. The shell of :src:`tasks/nix/develop`
  has it. Outside that shell, put ``~/.local/bin`` on your ``PATH``.
- The server's port free (:ref:`kvcache-configurations`).

Every CUDA program that Nix builds looks for the driver's libraries at that
path. Only NixOS has it. On another distribution, make the path, as root, a
link to a directory that holds links to the host's ``libcuda.so*`` and
``libnvidia*.so*``, and to no other library of the host. The system empties
``/run`` at each boot, so make the link again after each boot. No task makes
the link, because no task runs as root.

.. _ebpf-syscall: https://github.com/SamsungDS/ebpf-syscall
.. _compute capability: https://developer.nvidia.com/cuda-gpus
.. _CUDA: https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/
.. _DGX Spark: https://docs.nvidia.com/dgx/dgx-spark/release-notes.html
.. _LMCache: https://docs.lmcache.ai
.. _lmcache-agentic-traces: https://huggingface.co/datasets/sammshen/lmcache-agentic-traces
.. _Nix: https://nixos.org
.. _PyTorch: https://pytorch.org
.. _vLLM: https://docs.vllm.ai
