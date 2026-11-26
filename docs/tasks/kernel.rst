.. SPDX-License-Identifier: copyleft-next-0.3.1

======
Kernel
======

The :term:`tasks <Task>` configure, build and clean a `Linux`_
:term:`tree <Tree>` with :cmd:`make`. The tree is yours. They change no file it
tracks, and write only in its ``build/``.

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
   $ tasks/kernel/sparse --directory ~/linux --object init/main.o
   $ tasks/kernel/smatch --directory ~/linux --object init/main.o

:src:`kconfig <tasks/kernel/kconfig>` makes ``build/.config`` with one of make's
:term:`configuration <Configuration>` targets, such as ``tinyconfig`` or
``defconfig``. :src:`build <tasks/kernel/build>` builds what that ``.config``
says, with a job for each processor.
:src:`modules_install <tasks/kernel/modules_install>` installs the
build's modules, stripped, into ``build/mod-install/``, which holds one
release: a guest mounts it as its ``/usr/lib/modules``. The modules are
installed in ``build/mod-install.new/`` and take the place of
``build/mod-install/`` in one step, so a guest that runs sees the old
release or the new and never a half. The old one stays as
``build/mod-install.old/`` until the next run.
:src:`compile_commands <tasks/kernel/compile_commands>` writes
``build/compile_commands.json``, the compiler's command line for each
file the build compiled, with make's target of that name. `clangd`_ and the
editors on it look for the file in ``build/`` of the tree a source file
is in. Its paths are those of the tree that was built.
:src:`compile_commands-from <tasks/kernel/compile_commands-from>` writes
the file of a tree that was not built from the file of a built worktree
of the same sources: each command line stays a command line of that
build, where the generated headers are, and reads the sources of your
tree. ``prep`` and ``prep-kernel`` run it for the tree you give them
(:doc:`/engines/dagu`). clangd takes the command lines of a build with
LLVM whole, and in the command lines of a GCC build reports the options
Clang lacks.
:src:`rust-analyzer <tasks/kernel/rust-analyzer>` writes
``build/rust-project.json`` for `rust-analyzer`_, of a build whose
``.config`` has Rust, and
:src:`rust-analyzer-from <tasks/kernel/rust-analyzer-from>` writes
the file of your tree from the file of a built worktree, as
``compile_commands-from`` does.
rust-analyzer reads the file at the top of a tree, where no task
writes: copy it there, or name it in your editor's ``linkedProjects``.
:src:`scripts_gdb <tasks/kernel/scripts_gdb>` makes the ``lx-``
commands that :cmd:`gdb` loads with ``build/vmlinux``. Both are make's
targets of those names:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/compile_commands --directory ~/linux
   $ tasks/kernel/compile_commands-from --directory ~/linux \
       --tree ~/linux-built
   $ tasks/kernel/rust-analyzer --directory ~/linux
   $ tasks/kernel/rust-analyzer-from --directory ~/linux \
       --tree ~/linux-built
   $ cp ~/linux/build/rust-project.json ~/linux
   $ tasks/kernel/scripts_gdb --directory ~/linux

:src:`install <tasks/kernel/install>` installs the build on the machine
it runs on, as root, with make's ``modules_install`` and ``install``:
the distribution's :cmd:`installkernel` places the image, makes the
initramfs and adds the bootloader's entry. It is for a guest of the
disk family (:doc:`qemu-system`) or a machine a test owns, never your
host: nothing of kdevops-ng runs as root there.

:src:`mrproper <tasks/kernel/mrproper>`
removes what `kbuild`_ made in ``build/``, the ``.config`` with it.
:src:`series <tasks/kernel/series>` names the commits of a range as the
series that the tree's records belong to (:ref:`records-series`).
:src:`checkpatch <tasks/kernel/checkpatch>` checks each commit of a range
with the tree's checkpatch.pl, ``--strict`` and ``--codespell``, before
a submission, as `submitting-patches.rst`_ asks. Without `codespell`_'s
dictionary checkpatch.pl says that it finds no typo, and checks the
rest. The task ran where checkpatch.pl printed
its ``total:`` summary: the errors and warnings it found are the result,
in the record with its exit status of 1, and not the task's failure.

Per-object checks
=================

:src:`sparse <tasks/kernel/sparse>` checks one object file with `sparse`_,
kbuild's ``C=2`` with its warnings made errors. :src:`smatch
<tasks/kernel/smatch>` checks one with `smatch`_, kbuild's ``C=2`` with
its fatal checks. smatch reports on its standard output, so its record
holds that output with make's progress: a silent make would send both to
``/dev/null``. Make exits 2 for what either finds, and the
record keeps that exit, but neither fails the task for it: the findings
are the result. The task fails where the checker did not run, as a
compile error of the object or a build that fails before the checker.
Each takes one object file at a time, so each file has its own result
and is checked again alone.

kbuild tries a checker on a file of its own before it checks with it.
Where that trial prints an error, as a sparse too old for the tree
does, kbuild warns that the checker ``is not available or not up to
date``, checks nothing and exits 0. :cmd:`krecord` files that run of
``sparse``, ``smatch`` or ``coccicheck`` as a skip, with kbuild's line
as its reason: a pass would stand for a check that did not happen.

A check also did not run where the tree has no target for it, as an
older tree has none for ``headercheck``. :cmd:`make` then says ``No rule
to make target``, and the run is filed as a skip with that line. A skip
is a result, as a test that a suite did not run is, and fails no task.
The records never hold a skip for a run, so the check is tried again
the next time.

:src:`objects <tasks/kernel/objects>` lists the object files to check:
the ones the build compiles from the C files the tree's series changes
(:ref:`records-series`), each as an ``object=`` fact. A C file the
configuration does not compile is an ``unbuilt=`` fact, so the files
that no check covers show. The lines are :cmd:`krecord`'s own, and
``objects=`` gives the length of the list. Run it after the build:

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/objects --directory ~/linux
   …
   object=init/main.o
   object=kernel/fork.o
   unbuilt=arch/arm64/kernel/setup.c
   objects=2

:src:`sources <tasks/kernel/sources>` lists the other files of the
series that a check reads, from ``build/.config`` and no build: the C
files and headers it changes as ``source=`` facts, the headers a build of the
architecture can compile as ``header=``, and the directories of
``Documentation`` with an ``index.rst`` as ``sphinxdir=``, each list
with its length. Then it says, by the paths the series changes, which
parts of the tree a check of the whole tree reads:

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

:src:`found <tasks/kernel/found>` asks whether the records already hold
the run a check would make: the same commit, ``.config``, command,
environment, and builds of the tools and the compiler. It takes the
check's name and the check's argument, an object, a file or a
directory, and asks :cmd:`krecord` with the options the check's own
task files its run with, which both read from
:src:`tasks/common/checks`. :cmd:`krecord` prints ``found=yes`` with
the run, its ``status=`` and its ``exit=``, or ``found=no``. A run that
found warnings is a run: it is found. A tree with changes not
committed never matches.

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/found --directory ~/linux --check sparse \
       --file init/main.o
   found=no

:src:`found-range <tasks/kernel/found-range>` asks the same of a check
that takes a range, as ``checkpatch`` or ``check-uapi``, and
:src:`found-tree <tasks/kernel/found-tree>` of one that takes the whole
tree or build, as ``checkstack``:

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/found-range --directory ~/linux --check checkpatch \
       --range v7.3..
   $ tasks/kernel/found-tree --directory ~/linux --check checkstack

A check of a build needs ``build/.config`` to ask, and none needs the
build itself.

.. _kernel-checks:

Checks
======

Each of these runs one tool the kernel's own documentation names for a
submission, `submit-checklist.rst`_ and `dev-tools`_, and leaves one
record of it. A check runs make's target where the kernel's Makefile
has one, and the tree's script where it has none. A check that takes
an object file takes one from the list of ``objects``, and one that
takes a file or a directory takes one from the lists of ``sources``:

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
     - ``--object``
     - ``make C=2 CF=-Wsparse-error OBJECT``
   * - :src:`smatch <tasks/kernel/smatch>`
     - ``--object``
     - ``make C=2 CHECK="smatch --project=kernel --fatal-checks" OBJECT``
   * - :src:`get_maintainer <tasks/kernel/get_maintainer>`
     - ``--range``
     - ``scripts/get_maintainer.pl`` on the range's patches
   * - :src:`check-uapi <tasks/kernel/check-uapi>`
     - ``--past-ref``
     - ``scripts/check-uapi.sh -b HEAD -p REF``
   * - :src:`w1 <tasks/kernel/w1>`
     - ``--object``
     - ``make W=1e OBJECT``
   * - :src:`coccicheck <tasks/kernel/coccicheck>`
     - ``--object``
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

``w1``, ``coccicheck``, ``headercheck``, ``checkstack``, ``clippy``,
``rustdoc``, ``rusttest`` and the two Clang checks read the build, and
their records lie under its configuration. ``w1`` is filed under the
compiler's name, ``gcc/`` or ``clang/``. The others read the commit
alone and need no ``.config``.

``make clang-tidy`` and ``make clang-analyzer`` check every C file the
build compiled, and ask for a build under ``LLVM=1``: on one that GCC
compiled make says ``requires CC=clang`` and the task fails.
``includecheck`` and ``versioncheck`` read every C file, header and
assembly file of the tree. None of the four takes a file, so the
findings a series adds show as the lines that the output of the series'
record has and the output of the base's record lacks.

A check's findings are its result and no failure of the task
(:ref:`tasks-unit`). Where the tool exits with another status for a
finding the record keeps that status, as 3 of ``kernel-doc`` for a
warning and 1 of ``check-uapi.sh`` for a break. A tool that reports
and exits 0 whatever it found, as ``make includecheck`` or
``get_maintainer.pl``, leaves a record that passes, with its report as
the record's output.

``get_maintainer`` writes the range's patches to
``build/logs/kernel-get_maintainer/patches/`` first, and
``headercheck`` removes kbuild's stamp of the header, which would skip
a header checked before. ``htmldocs`` builds from a fresh Sphinx
environment, since Sphinx warns of a page only as it reads it.

.. _kernel-configuration:

Configuration
=============

:src:`merge_config <tasks/kernel/merge_config>` makes ``build/.config``
from the `kfragments`_ fragments that the profiles ``--profile`` names
list, with the tree's ``merge_config.sh``. It names them through
``build/kfragments``, a link to the vendored copy, so the command line
and its output hold no path of your host. The profile names stay in
``build/.config.name`` and the fragments merged in
``build/.config.fragments``, which name the build's configuration and
the command for its :term:`record <Record>`:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/kernel/merge_config --directory ~/linux --profile xfs-filesystem
   $ tasks/kernel/merge_config --directory ~/linux \
       --profile block-layer+nvm-express-driver

A profile is a file under :src:`tasks/kernel/files/profiles`, named
after the MAINTAINERS entry whose files it configures, ``block-layer``
for BLOCK LAYER, and its second line names the entry. ``fstests`` names
none: it configures the guest `fstests`_ runs in, and goes with a
filesystem's profile. ``guest`` names none either: it configures a
kernel that boots a distribution's userspace under QEMU, and goes with
the profile of what is under test, as ``guest+block-layer``.
``blktests`` builds what `blktests`_ requires of a kernel, and joins
both: ``guest+blktests+block-layer``. ``fedora`` builds what Fedora's
userspace requires beyond the other profiles, the audit subsystem its
boot starts a daemon for, and joins them where the guest's disk is a
Fedora image:
``guest+fedora+blktests+block-layer``. ``uefi`` builds the EFI
support a kernel needs where UEFI firmware starts the bootloader, as in
a machine of the disk family with OVMF (:doc:`qemu-system`). The
fragments come from the vendored kfragments copy
(:doc:`/contributing/vendor`).

Every merge also takes ``core/localversion.config``, which sets
``CONFIG_LOCALVERSION_AUTO``. The kernel's release then names the commit
it was built from, as ``7.3.0-rc5-00135-g0123456789ab``, with ``-dirty``
after it where the tree has changes not committed. Without it kbuild
ends the release of any commit past a tag with a bare ``+``.

Names joined by ``+`` merge each named profile's fragments, each once,
in the order :src:`tasks/kernel/files/fragments` gives them: the base
first, and a built-in override after the fragment it overrides. A later
value wins, ``=m`` over an earlier ``=y`` included. The catalog holds
every fragment the vendored kfragments has, so a profile may list any of
them. ``${ARCH}`` in a fragment's name stands for the architecture:
``ARCH`` from the environment, else the host's machine as kfragments
names it, ``arm64`` or ``riscv``.

``merge_config.sh`` reports, for each fragment, the values it redefines
and each requested value the ``.config`` lost, an option whose
dependencies nothing met. It prints both on its standard output, so the
record has none of them (:doc:`/records`). They are in the task's
``stdout`` file (:ref:`tasks-unit`):

.. code-block:: console
   :class: cmd-host

   $ cat build/logs/kernel-merge_config/stdout

.. _requirements-kernel:

Requirements
============

The tasks that run :cmd:`make` run it with `GCC`_, and checkpatch.pl
needs `Perl`_. The second line of each list is for `Clang`_, under
``LLVM=1``, and the third for the object checks
(:doc:`/getting-started/requirements`):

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

The checks need more. The first line of each list is for
``checkpatch``'s ``--codespell``, the second for ``coccicheck``, with
`Coccinelle`_, the third for the two Clang checks, the fourth for
``check-uapi``, with :cmd:`abidiff` of `libabigail`_, the fifth for
``htmldocs``, with `Sphinx`_, and the last for the Rust checks, as the
kernel's `quick-start.rst`_ lists their toolchain:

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

      All but ``libpython3-dev``, ``python3-sphinx`` and ``rustc`` are
      in ``universe``:

      .. code-block:: console
         :class: cmd-host

         $ sudo add-apt-repository universe
         $ sudo apt install codespell
         $ sudo apt install coccinelle libpython3-dev ocaml
         $ sudo apt install clang-tidy
         $ sudo apt install abigail-tools
         $ sudo apt install python3-sphinx
         $ sudo apt install rustc rust-src bindgen rustfmt rust-clippy

The flake's shell has all of these but two: Coccinelle, which
`nixpkgs`_ marks broken, and codespell's dictionary. ``coccicheck``
does not run there.

:cmd:`krecord` names each tool by the package it comes from, and files
no record of a tool without a package: a Rust toolchain that :cmd:`rustup`
installed leaves the Rust checks without a record.

.. _requirements-coccicheck:

Debian's and Ubuntu's ``coccinelle`` alone does not run the kernel's
semantic patches, and Fedora's package does. :cmd:`spatch` loads Python's
library by the name ``libpython3.14.so``, which only
``libpython3-dev`` installs, and
without it ends with ``Py.find_library: unable to find the Python
library``. One of the kernel's patches holds OCaml, which
:cmd:`spatch` compiles as it runs: without ``ocaml`` it ends with ``No
OCaml compiler found!``, and coccicheck stops at the first patch that
fails. With the three packages a run prints kbuild's ``CHECK`` line and
what the patches report:

.. code-block:: console
   :class: cmd-host

   $ tasks/kernel/coccicheck --directory ~/linux --object block/bio.o
   …
     CHECK   block/bio.c
   ../block/bio.c:2007:26-36: WARNING: opportunity for ARRAY_END

Debian and Ubuntu ship no smatch: :doc:`smatch` builds and installs it
from its tree, and :doc:`sparse` a sparse newer than the distribution's
package.

Build directory
===============

kbuild keeps what it makes in ``build/`` of the tree, its ``O=``, apart
from the sources.

A tree has one build. kbuild can keep several beside one tree, and the
tasks do not: give each build a tree of its own, as :cmd:`git worktree`
adds one.

kbuild refuses to build apart from a tree that was built in place, and
the ``mrproper`` task cleans ``build/`` only. Clean such a tree yourself,
with ``make mrproper`` in it: that removes your own ``.config``, which no
task should do for you.

Reproducible builds
===================

The same commit, configuration and tools give the same files on any
host, as the kernel's `reproducible-builds.rst`_ describes. Every
task's :cmd:`make` takes the commit's date for the build date, the name
``kdevops-ng`` for the user and the host, 1 for the count of builds,
and maps the tree's path out of what the compilers write:

.. code-block:: console
   :class: cmd-host

   $ cat /proc/version
   Linux version 7.3.0-rc5-00135-g0123456789ab (kdevops-ng@kdevops-ng) … #1 SMP PREEMPT 2026-09-29T13:16:20+02:00

Two builds of one commit with the ``guest`` profile gave the same
``vmlinux``, ``bzImage``, ``System.map`` and modules. A Rust toolchain
under your home still leaves the paths of its own library in
``vmlinux``.

Architecture and compiler
=========================

``ARCH`` and ``LLVM`` come from the environment, and the log shows each
one that is set:

.. code-block:: console
   :class: cmd-host

   $ LLVM=1 tasks/kernel/build --directory ~/linux
   $ systemd-run --user --unit=kernel-build-12345.service … --setenv=LLVM=1 … make O=build --jobs=16

Systemd unit
============

Each task runs its tool in a unit named for the task, as
``kernel-build-12345.service`` (:ref:`tasks-unit`). In the tree the
unit may write ``build/`` only. The tasks take make's command line and
kbuild's variables from :src:`tasks/common/kbuild`.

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
.. _nixpkgs: https://github.com/NixOS/nixpkgs
.. _Perl: https://www.perl.org
.. _smatch: https://github.com/error27/smatch
.. _sparse: https://git.kernel.org/pub/scm/devel/sparse/sparse.git
.. _reproducible-builds.rst: https://docs.kernel.org/kbuild/reproducible-builds.html
.. _blktests: https://github.com/linux-blktests/blktests
.. _submitting-patches.rst: https://docs.kernel.org/process/submitting-patches.html
