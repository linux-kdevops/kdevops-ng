.. SPDX-License-Identifier: copyleft-next-0.3.1

======
Kernel
======

The :term:`tasks <Task>` on this page configure, build and clean a `Linux`_
:term:`tree <Tree>` with :cmd:`make`. The tree is yours. The tasks change no
file that it tracks, and they write only in its ``build/`` directory.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/kconfig --directory ~/linux --target tinyconfig
   $ tasks/kernel/build --directory ~/linux
   $ tasks/kernel/modules_install --directory ~/linux
   $ tasks/kernel/mrproper --directory ~/linux
   $ tasks/kernel/series --directory ~/linux --range v7.3..
   $ tasks/kernel/checkpatch --directory ~/linux --range v7.3..
   $ tasks/kernel/objects --directory ~/linux
   $ tasks/kernel/sparse --directory ~/linux --file init/main.o
   $ tasks/kernel/smatch --directory ~/linux --file init/main.o

:src:`kconfig <tasks/kernel/kconfig>` makes ``build/.config`` with one of make's
:term:`configuration <Configuration>` targets, such as ``tinyconfig`` or
``defconfig``. :src:`build <tasks/kernel/build>` builds what ``build/.config``
says, and runs one make job for each processor.

No task on this page starts a unit or writes a :term:`record <Record>`
(:ref:`tasks-unit`). :src:`tasks/krecords/run` writes the record of
``kconfig``, ``merge_config`` or ``build`` (:ref:`krecords-run`), and
:src:`record <tasks/kernel/record>` writes the record of a check
(:ref:`kernel-record`).

:src:`modules_install <tasks/kernel/modules_install>` installs the build's
modules, stripped, into ``build/mod-install/``. That directory holds one
release, and a guest mounts it as its ``/usr/lib/modules``. The task installs
the modules in ``build/mod-install.new/`` first, and that directory then takes
the place of ``build/mod-install/`` in one step. A running guest therefore sees
either the old release or the new release, and never a half-installed one. The
old release stays as ``build/mod-install.old/`` until the next run of the task.

:src:`compile_commands <tasks/kernel/compile_commands>` writes
``build/compile_commands.json`` with make's target of that name. The file holds
the compiler's command line for each file that the build compiled. `clangd`_,
and the editors that use clangd, look for the file in ``build/`` of the tree
that a source file is in. The paths in the file are those of the tree that was
built.

:src:`compile_commands-from <tasks/kernel/compile_commands-from>` writes the
file for a tree that was not built, from the file of a built worktree of the
same sources. Each command line stays a command line of the built worktree's
build, where the generated headers are, and reads the sources of your tree. The
``prep`` and ``prep-kernel`` workflows run the task for the tree you give them
(:doc:`/engines/dagu`). clangd takes the command lines of a build with LLVM as
they are. In the command lines of a GCC build, clangd reports the options that
Clang lacks.

:src:`rust-analyzer <tasks/kernel/rust-analyzer>` writes
``build/rust-project.json`` for `rust-analyzer`_. It needs a build whose
``.config`` has Rust. :src:`rust-analyzer-from
<tasks/kernel/rust-analyzer-from>` writes the file for your tree from the file
of a built worktree, as ``compile_commands-from`` does. rust-analyzer reads the
file at the top of a tree, where no task writes. Copy the file there, or name it
in your editor's ``linkedProjects``.

:src:`scripts_gdb <tasks/kernel/scripts_gdb>` makes the ``lx-`` commands that
:cmd:`gdb` loads with ``build/vmlinux``. The ``rust-analyzer`` and
``scripts_gdb`` tasks run make's targets of the same names:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/compile_commands --directory ~/linux
   $ tasks/kernel/compile_commands-from --directory ~/linux \
       --tree ~/linux-built
   $ tasks/kernel/rust-analyzer --directory ~/linux
   $ tasks/kernel/rust-analyzer-from --directory ~/linux \
       --tree ~/linux-built
   $ cp --verbose ~/linux/build/rust-project.json ~/linux
   $ tasks/kernel/scripts_gdb --directory ~/linux

:src:`install <tasks/kernel/install>` installs the build in the machine that
the task runs on, as root, with make's ``modules_install`` and ``install``
targets. The distribution's :cmd:`installkernel` places the image, makes the
initramfs and adds the bootloader's entry. In a guest of the disk family, the
``kernel-install`` workflow runs the task on the guest's node
(:doc:`qemu-system`, :ref:`engines-dagu-nodes`). On a machine
that a test owns, root runs the task by hand, and no workflow runs it there.
Never run it on your host, where no part of kdevops-ng runs as root. Where UEFI
firmware booted the machine, the task fails for a kernel without the EFI stub.

:src:`mrproper <tasks/kernel/mrproper>` removes what `kbuild`_ made in
``build/``, including the ``.config``.

:src:`series <tasks/kernel/series>` names the commits of a range as the series
that the tree's records belong to (:ref:`records-series`).

:src:`checkpatch <tasks/kernel/checkpatch>` checks each commit of a range with
the tree's checkpatch.pl, with ``--strict`` and ``--codespell``, before a
submission, as `submitting-patches.rst`_ asks. Without `codespell`_'s
dictionary, checkpatch.pl says that it finds no typo, and still checks the rest.
The task counts as run when checkpatch.pl printed its ``total:`` summary. The
errors and warnings that checkpatch.pl found are its findings. The record holds
them with the exit status of 1, and the task does not fail for them.

Per-object checks
=================

:src:`sparse <tasks/kernel/sparse>` checks one object file with `sparse`_, as
kbuild's ``C=2`` with its warnings made errors. :src:`smatch
<tasks/kernel/smatch>` checks one object file with `smatch`_, as kbuild's
``C=2`` with smatch's fatal checks.

smatch reports on its standard output. The task does not run make silently,
because a silent make would send that output and make's progress to
``/dev/null``. The smatch record therefore holds smatch's output together with
make's progress.

Make exits with status 2 when sparse or smatch finds something. The record keeps
that exit status, and neither task fails for it. A task fails when its checker
did not run, for example when the object does not compile or the build fails
before the checker starts.

``sparse`` and ``smatch`` each take one object file at a time. Each file
therefore has its own record, and a file can be checked again on its own.

Before kbuild checks with a checker, it tries the checker on a file of its own.
Where that trial prints an error, as a sparse too old for the tree does, kbuild
warns that the checker ``is not available or not up to date``, checks nothing
and exits 0. :cmd:`krecord` writes such a run of ``sparse``, ``smatch`` or
``coccicheck`` to the records as a skip, with kbuild's warning line as its
reason. A pass would claim a check that did not happen.

A check also did not run when the tree has no make target for it, as an older
tree has no ``headercheck`` target. :cmd:`make` then says ``No rule to make
target``, and :cmd:`krecord` writes the run to the records as a skip, with that
line as its reason. A skip is recorded like a test that a suite did not run, and
it fails no task. When :cmd:`krecord` searches the records, it does not count a
skip as a run of the check. The check is therefore tried again the next time.

:src:`objects <tasks/kernel/objects>` lists the object files to check. These are
the object files that the build compiles from the C files that the tree's series
changes (:ref:`records-series`). The task prints each one as an ``object=``
fact. A changed C file that the configuration does not compile is printed as an
``unbuilt=`` fact, which shows the files that no check covers. :cmd:`krecord`
prints these lines itself, and ``objects=`` gives the length of the list. Run
the task after the build:

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/objects --directory ~/linux
   …
   object=init/main.o
   object=kernel/fork.o
   unbuilt=arch/arm64/kernel/setup.c
   objects=2

:src:`sources <tasks/kernel/sources>` lists the other files of the series that a
check reads. It works from ``build/.config`` and needs no build. It prints three
lists, each followed by its length:

- the C files and headers that the series changes, as ``source=`` facts
- the headers that a build of the architecture can compile, as ``header=`` facts
- the directories of ``Documentation`` that have an ``index.rst``, as
  ``sphinxdir=`` facts

Then, from the paths that the series changes, the task says which parts of the
tree a check of the whole tree reads:

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/sources --directory ~/linux
   …
   source=block/bio.c
   source=include/linux/bio.h
   sources=2
   header=include/linux/bio.h
   headers=1
   sphinxdirs=0
   uapi=no
   kconfig=no
   maintainers=no
   documentation=no
   doctools=no
   rust=no

.. _kernel-found:

Recorded runs
=============

:src:`found <tasks/kernel/found>` asks whether the records already hold the run
that a check would make. A run matches when it has the same commit, ``.config``,
command, environment, and builds of the tools and the compiler. The task takes
the check's name. What the check looks at follows ``--``, as an option of
:cmd:`krecord`:

- ``--file`` with an object, a file or a directory
- ``--range`` with a range, for a check such as ``checkpatch`` or ``check-uapi``
- nothing for a check of the whole tree or build, such as ``checkstack``

:cmd:`krecord` prints ``found=yes`` with the run, its ``status=`` and its
``exit=``, or it prints ``found=no``. A run that found warnings is still a run,
and it is found. A tree with changes that are not committed never matches.

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/found --directory ~/linux --check sparse -- \
       --file init/main.o
   found=no
   $ tasks/kernel/found --directory ~/linux --check checkpatch -- \
       --range v7.3..
   $ tasks/kernel/found --directory ~/linux --check checkstack

``found`` needs ``build/.config`` to ask about a check of a build. It does not
need the build itself.

.. _kernel-record:

Record of a check
=================

:src:`record <tasks/kernel/record>` writes the record of a check that
:src:`tasks/systemd/run` ran as a unit (:ref:`tasks-run`). ``--unit`` names the
directory that ``tasks/systemd/run`` kept the check's output in. What the check
looked at follows ``--``, as it does for ``found``:

.. code-block:: console
   :class: cmd-host

   $ tasks/systemd/run \
       --directory ~/linux/build/logs/kernel-sparse/init/main.o \
       --property=ReadWritePaths=$HOME/linux/build -- \
       tasks/kernel/sparse --directory ~/linux --file init/main.o
   $ tasks/kernel/record --directory ~/linux --check sparse \
       --unit ~/linux/build/logs/kernel-sparse/init/main.o -- \
       --file init/main.o

The record holds the ``stderr`` file of that directory. For a check that
:src:`tasks/kernel/files/stdout` lists, the record holds the ``stdout`` file as
well, because the tool of such a check reports on its standard output.

``found`` and ``record`` give :cmd:`krecord` the same options for a check, so
``found`` asks for the run that ``record`` writes. The options of each check
are in the file named after the check under :src:`tasks/kernel/files/checks`,
one option on each line.

.. _kernel-checks:

Checks
======

Each of these tasks runs one tool that the kernel's own documentation names for
a submission, in `submit-checklist.rst`_ and `dev-tools`_. A check runs make's
target where the kernel's Makefile has one, and the tree's script where the
Makefile has none. A check that takes an object file takes it from the list
that ``objects`` prints. A check that takes a file or a directory takes it from
the lists that ``sources`` prints:

.. list-table::
   :header-rows: 1
   :widths: 28 22 50

   * - Task
     - Option
     - Command
   * - :src:`checkpatch <tasks/kernel/checkpatch>`
     - ``--range``
     - ``scripts/checkpatch.pl --strict --codespell --git RANGE``
   * - :src:`sparse <tasks/kernel/sparse>`
     - ``--file``
     - ``make C=2 CF=-Wsparse-error OBJECT``
   * - :src:`smatch <tasks/kernel/smatch>`
     - ``--file``
     - ``make C=2 CHECK="smatch --project=kernel --fatal-checks" OBJECT``
   * - :src:`get_maintainer <tasks/kernel/get_maintainer>`
     - ``--range``
     - ``scripts/get_maintainer.pl`` on the range's patches
   * - :src:`check-uapi <tasks/kernel/check-uapi>`
     - ``--past-ref``
     - ``scripts/check-uapi.sh -b HEAD -p REF``
   * - :src:`w1 <tasks/kernel/w1>`
     - ``--file``
     - ``make W=1e OBJECT``
   * - :src:`coccicheck <tasks/kernel/coccicheck>`
     - ``--file``
     - ``make C=2 CHECK='$(srctree)/scripts/coccicheck' OBJECT``
   * - :src:`kernel-doc <tasks/kernel/kernel-doc>`
     - ``--file``
     - ``scripts/kernel-doc --none --wall --werror FILE``
   * - :src:`headerdep <tasks/kernel/headerdep>`
     - ``--file``
     - ``scripts/headerdep.pl -I include FILE``
   * - :src:`headercheck <tasks/kernel/headercheck>`
     - ``--header-check``
     - ``make HEADER_CHECK=FILE headercheck``
   * - :src:`htmldocs <tasks/kernel/htmldocs>`
     - ``--sphinxdirs``
     - ``make SPHINXDIRS=DIR SPHINXOPTS=--fresh-env htmldocs``
   * - :src:`includecheck <tasks/kernel/includecheck>`
     -
     - ``make includecheck``
   * - :src:`versioncheck <tasks/kernel/versioncheck>`
     -
     - ``make versioncheck``
   * - :src:`clang-tidy <tasks/kernel/clang-tidy>`
     -
     - ``make clang-tidy``
   * - :src:`clang-analyzer <tasks/kernel/clang-analyzer>`
     -
     - ``make clang-analyzer``
   * - :src:`checkkconfigsymbols <tasks/kernel/checkkconfigsymbols>`
     -
     - ``scripts/checkkconfigsymbols.py``
   * - :src:`kconfig-sym-check <tasks/kernel/kconfig-sym-check>`
     -
     - ``make kconfig-sym-check``
   * - :src:`refcheckdocs <tasks/kernel/refcheckdocs>`
     -
     - ``make refcheckdocs``
   * - :src:`testdocs <tasks/kernel/testdocs>`
     -
     - ``make testdocs``
   * - :src:`get_maintainer-self-test <tasks/kernel/get_maintainer-self-test>`
     -
     - ``scripts/get_maintainer.pl --self-test=sections,patterns``
   * - :src:`checkstack <tasks/kernel/checkstack>`
     -
     - ``make checkstack``
   * - :src:`rustavailable <tasks/kernel/rustavailable>`
     -
     - ``make rustavailable``
   * - :src:`rustfmtcheck <tasks/kernel/rustfmtcheck>`
     -
     - ``make rustfmtcheck``
   * - :src:`clippy <tasks/kernel/clippy>`
     -
     - ``make CLIPPY=1``
   * - :src:`rustdoc <tasks/kernel/rustdoc>`
     -
     - ``make rustdoc``
   * - :src:`rusttest <tasks/kernel/rusttest>`
     -
     - ``make rusttest``

``sparse``, ``smatch``, ``w1``, ``coccicheck``, ``headercheck``,
``checkstack``, ``clippy``, ``rustdoc``, ``rusttest`` and the two Clang checks
read the build, and their records are stored under the build's configuration.
The records of ``w1`` are also stored under the compiler's name, ``gcc/`` or
``clang/``. The other checks read the commit alone and need no ``.config``.

``make clang-tidy`` and ``make clang-analyzer`` check every C file that the
build compiled, and they need a build made with ``LLVM=1``. On a build that GCC
compiled, make says ``requires CC=clang`` and the task fails. ``includecheck``
and ``versioncheck`` read every C file, header and assembly file of the tree.
None of these four checks takes a file. The findings that a series adds
therefore show as the lines that the output of the series' record has and the
output of the base's record lacks.

A check's findings do not make its task fail. Where the tool exits with a
nonzero status for a finding, the record keeps that status. For example,
``kernel-doc`` exits 3 for a warning, and ``check-uapi.sh`` exits 1 for a break.
A tool that reports and exits 0 whatever it found, such as ``make includecheck``
or ``get_maintainer.pl``, leaves a record that passes, with its report as the
record's output.

``get_maintainer`` first writes the range's patches to
``build/logs/kernel-get_maintainer/patches/``. ``headercheck`` removes kbuild's
stamp of the header, which would otherwise make kbuild skip a header that it
checked before. ``htmldocs`` builds from a fresh Sphinx environment, because
Sphinx warns about a page only when it reads that page.

.. _kernel-configuration:

Configuration
=============

:src:`merge_config <tasks/kernel/merge_config>` makes ``build/.config`` with the
tree's ``merge_config.sh``, from the `kfragments`_ fragments that the profiles
named by ``--profile`` list. The task names the fragments through
``build/kfragments``, a link to the vendored copy, so the command line and its
output hold no path of your host. The task writes the profile names to
``build/.config.name`` and the merged fragments to ``build/.config.fragments``.
These two files name the build's configuration and give the command line for its
:term:`record <Record>`:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/merge_config --directory ~/linux --profile xfs-filesystem
   $ tasks/kernel/merge_config --directory ~/linux \
       --profile block-layer+nvm-express-driver

A profile is a file under :src:`tasks/kernel/files/profiles`. It is named after
the MAINTAINERS entry whose files it configures, as ``block-layer`` for BLOCK
LAYER, and its second line names the entry. The profiles below go with other
profiles:

- ``fstests`` names no entry. It configures the guest that `fstests`_ runs in,
  and goes with a filesystem's profile.
- ``guest`` names no entry either. It configures a kernel that boots a
  distribution's userspace under QEMU, and goes with the profile of what is
  under test, as in ``guest+block-layer``.
- ``blktests`` builds what `blktests`_ requires of a kernel, and joins the
  ``guest`` and ``block-layer`` profiles: ``guest+blktests+block-layer``.
- ``fio`` builds the accounting of interrupt time that a sample of
  :doc:`fio` reads, and the BPF and blktrace support that a tool watching a
  sample needs. It joins the ``guest`` profile and the profile of what is
  under test: ``guest+fio+block-layer+nvm-express-driver``.
- ``fedora`` builds what Fedora's userspace requires beyond the other profiles,
  such as the audit subsystem that Fedora's boot starts a daemon for. It joins
  the other profiles where the guest's disk is a Fedora image:
  ``guest+fedora+blktests+block-layer``.
- ``uefi`` builds the EFI support that a kernel needs where UEFI firmware starts
  the bootloader, as in a machine of the disk family with OVMF
  (:doc:`qemu-system`).

The fragments come from the vendored kfragments copy
(:doc:`/contributing/vendor`).

Every merge also takes ``core/localversion.config``, which sets
``CONFIG_LOCALVERSION_AUTO``. With that option, the kernel's release names the
commit it was built from, as ``7.3.0-rc5-00135-g0123456789ab``. The release ends
in ``-dirty`` where the tree has changes that are not committed. Without the
option, kbuild ends the release of any commit past a tag with a bare ``+``.

When names are joined by ``+``, the merge takes the fragments of each named
profile, each fragment once, in the order that
:src:`tasks/kernel/files/fragments` gives them. The base fragment comes first,
and a built-in override comes after the fragment it overrides. A later value
wins, including ``=m`` over an earlier ``=y``. The catalog holds every fragment
that the vendored kfragments copy has, so a profile may list any of them.

``${ARCH}`` in a fragment's name stands for the architecture. The architecture
is ``ARCH`` from the environment, or else the host's machine as kfragments names
it, such as ``arm64`` or ``riscv``.

For each fragment, ``merge_config.sh`` reports the values that the fragment
redefines. It also reports each requested value that the ``.config`` lost, which
is an option whose dependencies nothing met. ``merge_config.sh`` prints both
reports on its standard output, so a record holds neither of them
(:doc:`/records`). When ``merge_config`` runs as a unit (:ref:`tasks-run`), the
reports are in the ``stdout`` file of the directory that keeps its output:

.. code-block:: console
   :class: cmd-host

   $ tasks/systemd/run --directory ~/linux/build/logs/kernel-merge_config \
       --property=ReadWritePaths=$HOME/linux/build -- \
       tasks/kernel/merge_config --directory ~/linux --profile xfs-filesystem
   $ cat ~/linux/build/logs/kernel-merge_config/stdout

.. _requirements-kernel:

Requirements
============

The tasks that run :cmd:`make` run it with `GCC`_, and checkpatch.pl needs
`Perl`_. The second line of each list below is for `Clang`_, under ``LLVM=1``.
The third line is for the object checks (:doc:`/getting-started/requirements`):

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install build-essential bc bison flex kmod libelf-dev libssl-dev
         $ sudo apt install clang lld llvm
         $ sudo apt install sparse

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install gcc make perl bc bison flex kmod \
             elfutils-libelf-devel openssl-devel
         $ sudo dnf install clang lld llvm
         $ sudo dnf install sparse smatch

   .. tab-item:: Ubuntu
      :sync: ubuntu

      Clang and sparse are in ``universe``:

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install build-essential bc bison flex kmod libelf-dev libssl-dev
         $ sudo add-apt-repository universe
         $ sudo apt install clang lld llvm
         $ sudo apt install sparse

The checks need more packages. The lines of each list below are for these
checks:

- the first line for ``checkpatch``'s ``--codespell``
- the second line for ``coccicheck``, with `Coccinelle`_
- the third line for the two Clang checks
- the fourth line for ``check-uapi``, with :cmd:`abidiff` of `libabigail`_
- the fifth line for ``htmldocs``, with `Sphinx`_
- the last line for the Rust checks, whose toolchain the kernel's
  `quick-start.rst`_ lists

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install codespell
         $ sudo apt install coccinelle libpython3-dev ocaml
         $ sudo apt install clang-tidy
         $ sudo apt install abigail-tools
         $ sudo apt install python3-sphinx
         $ sudo apt install rustc rust-src bindgen rustfmt rust-clippy

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install codespell
         $ sudo dnf install coccinelle
         $ sudo dnf install clang-tools-extra
         $ sudo dnf install libabigail
         $ sudo dnf install python3-sphinx
         $ sudo dnf install rust rust-src bindgen-cli rustfmt clippy

   .. tab-item:: Ubuntu
      :sync: ubuntu

      All of these packages but ``libpython3-dev``, ``python3-sphinx`` and
      ``rustc`` are in ``universe``:

      .. code-block:: console
         :class: cmd-host

         $ sudo add-apt-repository universe
         $ sudo apt install codespell
         $ sudo apt install coccinelle libpython3-dev ocaml
         $ sudo apt install clang-tidy
         $ sudo apt install abigail-tools
         $ sudo apt install python3-sphinx
         $ sudo apt install rustc rust-src bindgen rustfmt rust-clippy

The flake's shell has all of these tools.

:cmd:`krecord` names each tool by the package it comes from, and writes no
record for a tool that comes from no package. A Rust toolchain that
:cmd:`rustup` installed therefore leaves the Rust checks without a record.

.. _requirements-coccicheck:

Debian's and Ubuntu's ``coccinelle`` package does not run the kernel's semantic
patches on its own, and Fedora's package does. :cmd:`spatch` loads Python's
library by the name ``libpython3.14.so``, which only ``libpython3-dev``
installs. Without that package, spatch ends with ``Py.find_library: unable to
find the Python library``.

One of the kernel's semantic patches holds OCaml, which :cmd:`spatch` compiles
as it runs. Without ``ocaml``, spatch ends with ``No OCaml compiler found!``,
and coccicheck stops at the first patch that fails. With the three packages
installed, a run prints kbuild's ``CHECK`` line and what the patches report:

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/coccicheck --directory ~/linux --file block/bio.o
   …
     CHECK   block/bio.c
   ../block/bio.c:2007:26-36: WARNING: opportunity for ARRAY_END

Debian and Ubuntu ship no smatch package. :doc:`smatch` builds and installs
smatch from its tree, and :doc:`sparse` builds and installs a sparse newer than
the distribution's package.

Build directory
===============

kbuild keeps what it makes in ``build/`` of the tree, apart from the sources.
``build/`` is the tree's ``O=`` directory.

A tree has one build. kbuild can keep several builds beside one tree, but the
tasks do not. Give each build a tree of its own, such as one that
:cmd:`git worktree` adds.

kbuild refuses to build in a separate directory when the tree was built in
place, and the ``mrproper`` task cleans only ``build/``. Clean such a tree
yourself, with ``make mrproper`` in the tree. That command removes your own
``.config``, which no task should do for you.

Reproducible builds
===================

The same commit, configuration and tools give the same files on any host, as the
kernel's `reproducible-builds.rst`_ describes. Each task that
compiles sets these, ``build`` and the checks that build an object. A task
that compiles nothing, as ``kconfig``, ``includecheck`` or ``htmldocs``,
sets none:

- the commit's date as the build date
- the name ``kdevops-ng`` for the user and for the host
- 1 as the build number, the ``#1`` that ``/proc/version`` shows
- a map that removes the tree's path from what the compilers write

.. code-block:: console
   :class: cmd-host

   $ cat /proc/version
   Linux version 7.3.0-rc5-00135-g0123456789ab (kdevops-ng@kdevops-ng) … #1 SMP PREEMPT 2026-09-29T13:16:20+02:00

Two builds of one commit with the ``guest`` profile gave the same ``vmlinux``,
``bzImage``, ``System.map`` and modules. A Rust toolchain under your home
directory still leaves the paths of its own library in ``vmlinux``.

Architecture and compiler
=========================

The :cmd:`make` of a task reads ``ARCH`` and ``LLVM`` from your shell:

.. code-block:: console
   :class: cmd-host

   $ LLVM=1 tasks/kernel/build --directory ~/linux
   $ LLVM=1 tasks/kernel/checkstack --directory ~/linux

A unit of :src:`tasks/systemd/run` receives neither variable from your shell.
Give the variable as ``--setenv=LLVM=1`` before the ``--`` (:ref:`tasks-run`).

Systemd unit
============

The workflows run the build tasks, the checks, ``compile_commands`` and
``rust-analyzer`` through :src:`tasks/systemd/run` (:doc:`/engines/dagu`). The
unit of a task is named for the task, such as
``kernel-checkstack-12345.service``. The unit sees the tree read-only and may
write ``build/`` of the tree. The directory that keeps the unit's output is
named for the task too, under ``build/logs/`` of the tree. A check of one object
or file adds the path of that object or file:

.. code-block:: text

   build/logs/
   ├── kernel-build/
   │   ├── stdout                what make printed
   │   └── stderr                its warnings and errors
   ├── kernel-checkstack/
   │   ├── stdout
   │   └── stderr
   └── kernel-sparse/
       └── init/main.o/          a check of one object or file
           ├── stdout
           └── stderr

.. _Clang: https://clang.llvm.org
.. _codespell: https://github.com/codespell-project/codespell
.. _Coccinelle: https://coccinelle.gitlabpages.inria.fr/website/
.. _dev-tools: https://docs.kernel.org/dev-tools/index.html
.. _libabigail: https://sourceware.org/libabigail/
.. _rust-analyzer: https://rust-analyzer.github.io
.. _quick-start.rst: https://docs.kernel.org/rust/quick-start.html
.. _Sphinx: https://www.sphinx-doc.org
.. _submit-checklist.rst: https://docs.kernel.org/process/submit-checklist.html
.. _clangd: https://clangd.llvm.org/installation#project-setup
.. _fstests: https://git.kernel.org/pub/scm/fs/xfs/xfstests-dev.git
.. _GCC: https://gcc.gnu.org
.. _kbuild: https://docs.kernel.org/kbuild/index.html
.. _kfragments: https://github.com/linux-kdevops/kfragments
.. _Linux: https://kernel.org
.. _Perl: https://www.perl.org
.. _smatch: https://github.com/error27/smatch
.. _sparse: https://git.kernel.org/pub/scm/devel/sparse/sparse.git
.. _reproducible-builds.rst: https://docs.kernel.org/kbuild/reproducible-builds.html
.. _blktests: https://github.com/linux-blktests/blktests
.. _submitting-patches.rst: https://docs.kernel.org/process/submitting-patches.html
