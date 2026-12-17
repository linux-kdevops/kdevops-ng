.. SPDX-License-Identifier: copyleft-next-0.3.1

============
Requirements
============

kdevops-ng needs `Linux`_ with `systemd`_, and `Git`_ to clone it. A
:term:`task <Task>` calls every other :term:`tool <Tool>` by its name. The
:term:`host <Host>`'s :term:`distribution <Distribution>` provides those tools.

Distributions
=============

kdevops-ng runs on any distribution that has systemd 259.2. `Debian`_ has
it from release 14, which is now testing, `Fedora`_ from release 44 and
`Ubuntu`_ from release 26.04 LTS. kdevops-ng provides the list of
packages to install on each of the three, and a flake for `Nix`_.

An earlier release runs kdevops-ng with Nix, down to systemd 255, which
Ubuntu 24.04 LTS has. The flake's shell has the newer programs that the
tasks call, and :cmd:`ssh` reaches a guest by its vsock number
(:ref:`guest-ssh`).

Before systemd 254, your service manager keeps the state of a unit under
``~/.config`` and not under ``~/.local/state``. On such a host, set
``XDG_STATE_HOME`` before you install or run anything, and log in again.
The tasks and :cmd:`krecord` then keep their state there too:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ echo 'export XDG_STATE_HOME=$HOME/.config' >> ~/.bash_profile

Where a page names ``~/.local/state``, such a host has ``~/.config``.
The records are then in ``~/.config/krecords``, and a repository of
records is cloned there (:doc:`/records`).

Nix is recommended because the flake pins the version of each tool that
it provides. Two hosts then use identical builds of those tools, and
every :doc:`record </records>` identifies the builds.

No task installs a package of a distribution or runs :cmd:`sudo`. You
install the tools once, and tasks and :term:`workflows <Workflow>` are
then the same on every distribution.

Nix
---

Nix is a package manager and installs beside the packages of another
distribution. The host's distribution then provides only the kernel and
systemd.

Installation
~~~~~~~~~~~~

Install Nix as its manual describes, as a `multi-user`_ or a
`single-user`_ installation:

.. tab-set::

   .. tab-item:: Multi-user

      .. code-block:: console
         :caption: host
         :class: cmd-host

         $ curl --proto '=https' --tlsv1.2 --location \
             https://nixos.org/nix/install | sh -s -- --daemon

   .. tab-item:: Single-user

      .. code-block:: console
         :caption: host
         :class: cmd-host

         $ curl --proto '=https' --tlsv1.2 --location \
             https://nixos.org/nix/install | sh -s -- --no-daemon

Configuration
~~~~~~~~~~~~~

The flake of kdevops-ng needs the :cmd:`nix` command and flakes, and Nix
enables neither by default. Enable both once for your user:

.. code-block:: console
   :class: cmd-host

   $ mkdir --parents --verbose ~/.config/nix

.. code-block:: ini
   :caption: ~/.config/nix/nix.conf

   experimental-features = nix-command flakes

Nix reads ``/etc/nix/nix.conf`` first, for every user, and then this file.
`nix.conf`_ in the manual lists each setting.

Tools
~~~~~

With Nix, the flake of kdevops-ng replaces the package lists on these
pages, apart from what root installs for the host: the keys of the
distributions' images (:ref:`requirements-libguestfs`) and driverctl.
On an arm64 host the flake has no ``guestfs-tools``, because nixpkgs has
the appliance of libguestfs for x86 alone. No task of :doc:`/tasks/libguestfs`
runs on such a host.

The flake follows the ``nixos-26.11`` release of `nixpkgs`_.
:src:`flake.lock` pins each commit that Nix builds a tool from, and no
tool changes until that file does. A guest's system has a flake and a
lock of its own (:doc:`/tasks/knix`, :doc:`/tasks/nix`).
:src:`tasks/nix/develop` opens a shell that has the flake's tools and
none of the host's:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/nix/develop

The task runs :cmd:`nix` ``develop`` with ``--ignore-env``, which leaves
your ``PATH`` out of the shell. It keeps ``HOME``, ``XDG_RUNTIME_DIR``
and ``DBUS_SESSION_BUS_ADDRESS``, the home and the service manager's bus
that a task takes from your session. It also keeps ``XDG_STATE_HOME``
where you set one, ``NIX_SSL_CERT_FILE``, which a single-user
installation sets, and ``TERM``, the type of your terminal. The shell
reads no ``~/.bashrc``. Its colours and prompt come from
:src:`tasks/nix/files/bashrc`.

Debian, Fedora and Ubuntu
-------------------------

Root installs the packages once. :src:`tasks/systemd/run`, the tasks
of :doc:`/tasks/qemu-system` and the ``machine`` tasks of
:doc:`/tasks/knix` and :doc:`/tasks/nix` reach your service manager over
the D-Bus of your session. On a host without a desktop, Debian and Ubuntu
provide that session bus only with the ``dbus-user-session`` package.

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install git dbus-user-session

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install git

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install git dbus-user-session

.. _requirements-io:

I/O accounting
==============

A :doc:`record </records>` says how much a run read and wrote when your
service manager accounts for I/O. systemd gives a user's service manager
only the ``cpu``, ``memory`` and ``pids`` controllers. Root adds the ``io``
controller once:

.. code-block:: console
   :class: cmd-host

   $ sudo mkdir --parents --verbose /etc/systemd/system/user@.service.d

.. code-block:: ini
   :caption: /etc/systemd/system/user@.service.d/delegate.conf

   [Service]
   Delegate=pids memory cpu io

.. code-block:: console
   :class: cmd-host

   $ sudo systemctl daemon-reload

Your service manager reads its controllers once, as it starts. One that
was already running does not use ``io`` until it starts again, and it
keeps running for as long as you have a session open or your account
lingers. Reboot, or restart it, which ends every unit and session of
yours on the machine:

.. code-block:: console
   :class: cmd-host

   $ sudo systemctl restart "user@$UID.service"

Check that a unit of yours gets the kernel's I/O counters:

.. code-block:: console
   :class: cmd-host

   $ systemd-run --user --quiet --wait --pipe --property=IOAccounting=yes \
       sh -c 'ls /sys/fs/cgroup$(cut --delimiter=: --fields=3 /proc/self/cgroup)' |
       grep --line-regexp io.stat
   io.stat

A manager without the controller prints nothing.

Without the ``io`` controller, a record leaves out the I/O figures.
systemd accounts for network traffic only in system services. No record
therefore includes network traffic.

.. _requirements-qemu-system-generator:

qemu-system-generator
=====================

`qemu-system-generator`_ turns a ``.qemu`` file into the `systemd`_ units
that run a `QEMU`_ machine. Install it for your user from its sources.
Its `Installation`_ page has the details, and the install for every user
of the host.

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ git clone https://github.com/linux-kdevops/qemu-system-generator
   $ cd qemu-system-generator

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install make cargo scdoc virtiofsd socat qemu-system-x86
         $ make
         $ make install enable

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install make cargo scdoc virtiofsd socat qemu-system-x86
         $ make
         $ make install enable

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install make cargo scdoc virtiofsd socat qemu-system-x86
         $ make
         $ make install enable

   .. tab-item:: Nix
      :sync: nix

      .. code-block:: console
         :class: cmd-host

         $ nix profile add .
         $ systemctl --user enable --now \
             ~/.nix-profile/lib/systemd/user/qemu-system-generator.service \
             ~/.nix-profile/lib/systemd/user/qemu-system-generator.path

      Nix installs QEMU, ``virtiofsd`` and ``socat`` with the generator.

:cmd:`make` installs under ``~/.local``. The two units that
``make install enable`` and :cmd:`systemctl` enable run the generator at
login and whenever ``~/.config/qemu/systemd/`` changes.

A machine opens ``/dev/kvm`` and ``/dev/vhost-vsock``, which belong to the
``kvm`` group. Join the group, and log in again:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo usermod --append --groups kvm "$USER"

Your service manager starts the machine, and has the group only once it
starts again. It starts again after your last session ends, unless
lingering keeps it, and root can restart it. The restart stops every
unit of your service manager, a running machine included:

.. code-block:: console
   :class: cmd-host

   $ sudo systemctl restart "user@$UID.service"

On Ubuntu, AppArmor gives a user namespace its capabilities only for a
program that a profile names. ``virtiofsd`` sandboxes itself in a user
namespace, and no profile names the one Nix installs. Without one it
exits with ``CleanMount`` and ``PermissionDenied``, and the machine with
``vhost_backend_init failed``. Root writes the profile once:

.. code-block:: text
   :caption: /etc/apparmor.d/nix-virtiofsd

   abi <abi/4.0>,
   include <tunables/global>

   profile nix-virtiofsd /nix/store/*-virtiofsd-*/bin/virtiofsd flags=(unconfined) {
     userns,
     include if exists <local/nix-virtiofsd>
   }

.. code-block:: console
   :class: cmd-host

   $ sudo apparmor_parser --replace /etc/apparmor.d/nix-virtiofsd

.. _requirements-fio-device:

NVMe device
===========

A job on a real NVMe device needs root once, and only for that device. A
job overwrites the device, so the device must not hold anything you keep.
The device must also not be the disk the host boots from.

Find the device's PCI address and the namespace's ``wwid``. The ``wwid``
names the namespace whatever number the kernel gives it at boot:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ nvme list --verbose
   ...
   Device  Cntlid SN       MN       FR       TxPort Address       Subsystem    Namespaces
   ------- ------ -------- -------- -------- ------ ------------- ------------ ----------
   nvme1   0      S0000000 MODEL    FW000000 pcie   0000:41:00.0  nvme-subsys1 nvme1n1
   ...
   $ cat /sys/class/block/nvme1n1/wwid
   eui.0123456789abcdef

On bare metal, fio or any other tool runs as you and opens the namespace
for direct I/O. A udev rule matches that one namespace by its ``wwid``,
makes you its owner, turns off udev's watch on it (:ref:`udev-watch`), and
has the kernel build commands as large as the device takes, which a job
measures. Put your user name in place of ``YOU``:

.. code-block:: text
   :caption: /etc/udev/rules.d/70-nvme-eui.0123456789abcdef.rules

   SUBSYSTEM=="block", ENV{DEVTYPE}=="disk", ATTR{wwid}=="eui.0123456789abcdef", OWNER="YOU", MODE="0600", OPTIONS+="nowatch", ATTR{queue/max_sectors_kb}="%s{queue/max_hw_sectors_kb}"

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo udevadm control --reload-rules
   $ sudo udevadm trigger --verbose --subsystem-match=block --action=change

With the same permission, :cmd:`nvme` ``id-ctrl`` and ``id-ns`` read the
device for the record, on Linux 6.2 or later.

.. _requirements-passthrough:

PCI passthrough
===============

Skip this section unless a guest takes a PCI device of the host through
VFIO, as a guest takes an NVMe controller for fio (:ref:`fio-passthrough`).
The host's kernel then never drives the device. Root sets the host up
once. qemu-system-generator's `requirements`_ page has the details.

Find the device's address. For an NVMe controller, :cmd:`nvme`
``list --verbose`` prints the address beside the controller's model, its
serial number and its namespaces (:ref:`requirements-fio-device`). For
any other device, ``lspci`` prints the address in its first column, and
``-D`` adds the domain:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ lspci -D -nn
   0000:41:00.0 Non-Volatile memory controller [0108]: Samsung ... [144d:a80a]

The IOMMU has to be on. AMD's IOMMU is on by default. Intel's IOMMU is on
where the kernel's command line has ``intel_iommu=on``, or where the
distribution builds the kernel with it on, as Ubuntu does. With the IOMMU
off, the device has no ``iommu_group``. The device also has to be alone in
its IOMMU group. The device is alone where the group lists one address:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ ls /sys/bus/pci/devices/0000:41:00.0/iommu_group/devices
   0000:41:00.0

Root binds the device to ``vfio-pci``, and the binding holds across
boots. `driverctl`_ does both:

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install driverctl
         $ sudo driverctl --verbose set-override 0000:41:00.0 vfio-pci

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :class: cmd-host

         $ sudo dnf install driverctl
         $ sudo driverctl --verbose set-override 0000:41:00.0 vfio-pci

   .. tab-item:: Ubuntu
      :sync: ubuntu

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install driverctl
         $ sudo driverctl --verbose set-override 0000:41:00.0 vfio-pci

   .. tab-item:: Nix
      :sync: nix

      nixpkgs has no driverctl. Load ``vfio-pci`` at boot, and have a udev
      rule name it as the device's driver:

      .. code-block:: text
         :caption: /etc/modules-load.d/vfio-pci.conf

         vfio-pci

      .. code-block:: text
         :caption: /etc/udev/rules.d/10-vfio-pci.rules

         ACTION=="add", SUBSYSTEM=="pci", KERNEL=="0000:41:00.0", ATTR{driver_override}="vfio-pci"

      The rule binds the device at the next boot. To move the device
      now, load the module, replay the device's ``add`` event, unbind
      the device and have the kernel probe it again:

      .. code-block:: console
         :class: cmd-host

         $ sudo modprobe --verbose vfio-pci
         $ sudo udevadm control --reload-rules
         $ sudo udevadm trigger --verbose --action=add \
             /sys/bus/pci/devices/0000:41:00.0
         $ echo 0000:41:00.0 |
             sudo tee /sys/bus/pci/devices/0000:41:00.0/driver/unbind
         $ echo 0000:41:00.0 | sudo tee /sys/bus/pci/drivers_probe

Check the binding:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ basename "$(readlink /sys/bus/pci/devices/0000:41:00.0/driver)"
   vfio-pci

A udev rule then gives the VFIO nodes to the ``kvm`` group:

.. code-block:: text
   :caption: /etc/udev/rules.d/10-vfio-kvm.rules

   SUBSYSTEM=="vfio", GROUP="kvm", MODE="0660"
   SUBSYSTEM=="vfio-dev", GROUP="kvm", MODE="0660"
   SUBSYSTEM=="misc", KERNEL=="iommu", GROUP="kvm", MODE="0660"

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ sudo udevadm control --reload-rules
   $ sudo udevadm trigger --verbose --subsystem-match=vfio \
       --subsystem-match=vfio-dev
   $ sudo udevadm trigger --verbose --subsystem-match=misc \
       --sysname-match=iommu

A device that a guest takes pins the guest's memory. A user's service
manager may lock 8 MiB by default. Raise that limit for every user:

.. code-block:: console
   :class: cmd-host

   $ sudo mkdir --parents --verbose /etc/systemd/system/user@.service.d

.. code-block:: ini
   :caption: /etc/systemd/system/user@.service.d/memlock.conf

   [Service]
   LimitMEMLOCK=infinity

.. code-block:: console
   :class: cmd-host

   $ sudo systemctl daemon-reload

Your service manager gets the new limit when it next starts, at a reboot
or with a restart. A restart stops every unit that the service manager
runs:

.. code-block:: console
   :class: cmd-host

   $ sudo systemctl restart "user@$(id --user).service"
   $ systemctl show --property=LimitMEMLOCK "user@$(id --user).service"
   LimitMEMLOCK=infinity

The binding holds the device for the guests on every boot. The host's
kernel then has none of an NVMe controller's namespaces: no job runs on
the device on bare metal, and :cmd:`nvme` ``list`` leaves it out.

Root gives the device back to its driver before a run on bare metal, to
read a ``wwid`` that was not read before the binding, or before a guest
takes another device in its place. Stop each machine that takes the
device first:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ tasks/qemu-system/stop --machine fio-knix-mam-series
   $ sudo driverctl --verbose unset-override 0000:41:00.0
   $ basename "$(readlink /sys/bus/pci/devices/0000:41:00.0/driver)"
   nvme

Without driverctl, remove the rule of the device and reboot.

``set-override`` binds the device to ``vfio-pci`` again. The udev rule
of the VFIO nodes and the limit on locked memory hold for any device,
and need no second setup.

.. _requirements-frequency:

Processor frequency
===================

The fio tasks need the host's governor at ``performance``, for a job on
the host and for one in a guest. The governor sets the frequency of each
processor. ``schedutil``, ``ondemand`` and ``powersave`` lower it on a
processor with little load, and a job then takes more seconds for the
same instructions.

On one host, a job of merged writes kept the 48 processors of a guest
busy for 391 s under ``schedutil`` and for 142 s under ``performance``.
A job of unmerged writes took 233 s and 221 s. The first governor says
that merging costs processor time, and the second that it saves a third
of it. Throughput and latency were the same under both.

A guest needs no setting. QEMU gives a guest no control of the
frequency, so a guest's kernel has no governor. Each of the guest's
processors is a thread of QEMU on the host, and the host's governor
sets its frequency as it does for any thread.

Read the governor:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver
   intel_cpufreq
   $ cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
   schedutil

Root sets ``performance`` on every processor. The setting lasts until
the next boot:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ echo performance |
       sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

A record does not name the host's governor. The seconds in samples
taken under two governors do not compare, so file them in two branches
of the records. A :ref:`profile <fio-profile>` counts instructions,
which no governor changes.

Requirements of each part
=========================

Each part of kdevops-ng lists the tools it needs on its own page:

- :ref:`The b4 tasks <requirements-b4>`: `b4`_, Git and `GnuPG`_.
- :ref:`The git task <requirements-git>`: Git.
- :ref:`The libguestfs tasks <requirements-libguestfs>`: `curl`_, GnuPG
  and two packages that hold distributions' GPG keys.
- :ref:`The knix tasks <requirements-knix>`: Nix.
- :ref:`The dracut task <requirements-dracut>`: `dracut`_.
- :ref:`The fio tasks <requirements-fio>`: :cmd:`jq`, the host's
  :ref:`governor <requirements-frequency>`, and for a real device
  :ref:`root's one-time setup of it <requirements-fio-device>`.
- :ref:`The kernel tasks <requirements-kernel>`: :cmd:`make`, a compiler
  and `Perl`_, and for each check the tool that the check runs.
- :ref:`The QEMU tasks <requirements-qemu>`: `Meson`_, :cmd:`make`, a
  compiler and `Perl`_.
- :ref:`The lorefetch tasks <requirements-lorefetch>`: `Go`_.
- :ref:`The Dagu tasks <engines-dagu-install>`: `Go`_, and :cmd:`jq` for
  the workflows.
- :ref:`The smatch tasks <requirements-smatch>`: :cmd:`make`, a compiler
  and two libraries.
- :ref:`The sparse tasks <requirements-sparse>`: :cmd:`make` and a
  compiler.
- :ref:`Records <requirements-records>`: `kresults`_' :cmd:`krecord`, and a name
  for your :term:`lab <Lab>`.
- :ref:`A change to kdevops-ng <requirements-contributing>`: the checks, and
  `Sphinx`_ for these pages.
- :ref:`Vendored projects <requirements-vendor>`: `git-subrepo`_.

.. _b4: https://b4.docs.kernel.org
.. _curl: https://curl.se
.. _Debian: https://www.debian.org/releases/testing/
.. _driverctl: https://gitlab.com/driverctl/driverctl
.. _dracut: https://dracut-ng.github.io/dracut-ng/
.. _Go: https://go.dev
.. _Fedora: https://docs.fedoraproject.org/en-US/releases/rawhide/
.. _Installation: https://qemu-system-generator.readthedocs.io/en/latest/getting-started/installation.html
.. _Git: https://git-scm.com
.. _GnuPG: https://gnupg.org
.. _git-subrepo: https://github.com/ingydotnet/git-subrepo
.. _kresults: https://github.com/linux-kdevops/kresults
.. _Linux: https://kernel.org
.. _Meson: https://mesonbuild.com
.. _multi-user: https://nix.dev/manual/nix/2.34/installation/multi-user
.. _Nix: https://nixos.org
.. _nix.conf: https://nix.dev/manual/nix/2.34/command-ref/conf-file
.. _nixpkgs: https://github.com/NixOS/nixpkgs
.. _Perl: https://www.perl.org
.. _single-user: https://nix.dev/manual/nix/2.34/installation/single-user
.. _QEMU: https://www.qemu.org
.. _qemu-system-generator: https://github.com/linux-kdevops/qemu-system-generator
.. _requirements: https://qemu-system-generator.readthedocs.io/en/latest/getting-started/requirements.html#pci-passthrough
.. _service manager: https://www.freedesktop.org/software/systemd/man/latest/systemd.html
.. _Sphinx: https://www.sphinx-doc.org
.. _systemd: https://systemd.io
.. _Ubuntu: https://wiki.ubuntu.com/Releases
.. _unit: https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
