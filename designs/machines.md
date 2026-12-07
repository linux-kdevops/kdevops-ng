<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Roles of a machine

A run involves up to three machines, and each has one role in it. The
role says what runs on the machine and who may act as root there. A
role belongs to a run and not to the hardware: one machine is
controller and host at once, which is how every run works today.

## 1. Roles

- Controller. The machine a developer starts a workflow from. It
  holds the engine that receives the run, and the engine sends each
  workflow to a worker of its own on a host. A controller exists only
  where an engine does: a developer who runs a task by hand is on the
  host, which has to be Linux, and names the machine with `--host`.
  A controller needs no Linux tree, no KVM and no systemd, so a laptop
  of another operating system can be one. One machine may be both
  controller and host, with the engine and its tasks on it.
- Host. The machine that runs the tasks of a workflow, as the developer
  and on the developer's service manager (principle 1). It holds the
  checkout, the tools, the trees and the records. It may run guests.
- Machine under test. The machine that boots the kernel under test,
  which a task whose unit runs in it names with `--host`, systemd's
  own option. systemd's `--machine` reaches a local container alone
  (`src/libsystemd/sd-bus/bus-container.c`), so it names no guest. The
  word host is the role above everywhere else. It is one of two kinds:
  - Guest. A virtual machine that a run makes on a host and removes
    again. Its method says where its system comes from: `disk`, an
    image that `tasks/libguestfs` prepares, or `knix`, a closure of
    the Nix store.
  - Bare-metal machine. A machine that no run made, which boots the
    kernel under test from its own disk.
- Runner. A host that is given up to runs, as the image of a CI
  system's runner is. Nobody works on it, and it can be made again.
  That is the one difference from a host, and it is what allows a run
  to prepare it as root.

Ansible's inventory, and kdevops with it, names two of these: the
control node and the target nodes. A target node is what this page
calls a machine under test, whether a guest or bare metal. kdevops has
no host apart from the controller, since the controller reaches every
target itself. The glossary keeps "node" out (`docs/terms.rst`), so the
names here are controller, host, guest, bare-metal machine and runner.

## 2. Examples

- A laptop starts a run and a server does the work. The laptop is the
  controller, and the server is the host. The engine on the laptop
  sends the workflow to the engine's worker on the server.
- A server builds kernels and tests them in guests. The server is a
  host. Every task runs as the developer. What needs root, as the `kvm`
  group, the developer sets up once by hand from the list in
  `docs/getting-started/requirements.rst`. No workflow installs a
  kernel on it or runs a suite on its own kernel.
- A server is set aside for tests. The server is a runner. One
  workflow prepares it as root, once. After that it works as a host:
  it runs guests and tests them in user mode. It may also be the
  machine under test itself: a workflow installs the tree's kernel on
  it, restarts it, and runs a suite on it with `--host .host`.

## 3. Root on each role

| Role               | A task acts as root     | Root's setup               |
|--------------------|-------------------------|----------------------------|
| Controller         | never                   | none                       |
| Host               | never                   | by the developer, once     |
| Guest              | yes, the run made it    | in the image, before boot  |
| Bare-metal machine | yes, for a suite's tool | by its administrator, once |
| Runner             | in its setup workflow   | by that workflow, once     |

- A host is where a person works, so a run changes nothing of it
  behind the developer's back (principle 1). `tasks/common/unit`
  refuses a privileged unit of the developer's own manager.
- A guest is the run's own, so its root is the run's too.
- A bare-metal machine under test runs a suite's tool as root, since
  the tool loads modules and formats devices. Its administrator grants
  that once (6).
- A runner is prepared by a workflow that runs as root, and by no
  other. Once prepared, it is a host, and no later workflow acts as
  root on it outside a suite's unit.

## 4. Tasks, units and workflows by role

A task does not know its role. It runs where it is started, and
`--host` names what it works on: a guest's name, or `.host` for the
machine it runs on (5). The same file therefore
serves a host, a guest and a runner.

A unit runs the tool. On a host it is a unit of the developer's
manager. In a machine under test it is a unit of the system manager,
which `tasks/common/manager` picks from the name.

A workflow belongs to an engine, and the engine picks the host that
runs it (E4). A controller that is not the host needs an engine that
sends a workflow to another machine, as Dagu does with a worker.

## 5. Machine and host of a task

Two things say where work happens, and each has one owner.

- The machine under test is an option of the task, `--host NAME`. It
  is what the task works on, as `--device` is (I1), and the task holds
  nothing else of it: no address, no user, no key and no `ssh`.
  `systemctl --host` and `systemd-run --host` run the developer's `ssh`,
  and `~/.ssh/guests.conf` says how each name is reached
  (`docs/getting-started/guest.rst`). That file is what an inventory is
  to Ansible, and a guest in a cloud is one more `Host` entry of it.
- The host that runs a task is the engine's choice. A task runs where
  it is started (`designs/tasks.md`, 1) and takes no option for
  another host. An engine that runs steps on several hosts, as Dagu
  does with its workers, sends a workflow to the host that has what the
  workflow needs: the tree, the drive, the guests.

`tasks/common/manager` gives a task the service manager its machine
names. A task whose unit runs in its machine hands that file the name
as `$host`. A guest's system manager is reached with `--host`. The
machine `.host` is the developer's own manager, and root's own where
root runs the task in a guest. `tasks/common/unit` and the `is-active`
tasks take the manager from that file.

`.host` is the machine a task runs on, and that machine's hostname is
its name: a family's template boots each guest with
`systemd.hostname=` set to the machine's name. `tasks/common/host`
reads it for the tasks of blktests, fstests and pynfs. A task in the
guest thus takes the transport, the section or the version from the
same name as on the host, and writes its results to the same
directory, where `record` on the host finds them.

An engine does not reach the machine under test for a task:

- The tasks that run on the host need the machine's name whatever
  starts the suite. `record` reads the machine's QEMU and its console,
  and the tasks of `tasks/qemu-system` start and reset it. A workflow
  whose engine reached the guest would still name the machine in every
  other step.
- A unit started with `--host` outlives the connection, and a later
  start joins it by name (`designs/guests.md`, 8). A task that an
  engine runs in the guest over ssh ends with the connection, and stops
  its unit as it ends
  (U6).
- The engine would hold what `~/.ssh/guests.conf` holds. Dagu's ssh step
  takes the address, the user and the key in the workflow and has no
  `ProxyCommand`, which is how ssh reaches a guest over vsock. Every
  engine would need its own way to a guest, which E3 does not ask for.
- A developer or an engine can still run a task in the guest:
  `ssh NAME tasks/blktests/start ... --host .host` is the same task.

A guest is not a host that an engine sends steps to:

- A run makes the guest and boots the kernel under test in it, and that
  kernel panics and hangs. An engine's process in the guest would die
  with the step it ran. The tasks that file the crash and reset the
  machine run on the host.
- Every disk would hold the engine and a unit that stays, and a disk
  holds no unit that runs a suite (`designs/suites.md`, 2).
- A series makes one machine for each group of its base and one for
  each group of the series, and each machine lasts one run.

A machine that no run made is a host: bare metal, or an instance of a
cloud, booted into the kernel under test (`designs/guests.md`, 2a
and 9b). The workflow runs
there and its tasks take `--host .host`, as `fio-host` does. Such a
machine is not named with `--host` as it stands. A unit started with
`--host` reads the checkout and writes its results at the host's
paths, which only a guest that shares the developer's home has
(`designs/guests.md`, 5, and section 6).

## 6. Remote machines under test

A machine under test is one of three kinds, and the kinds differ in
what the machine shares with the host:

- A guest of the host. A run makes it, its root takes the developer's
  key, and it mounts the developer's home at the host's paths
  (`designs/guests.md`, 5). A
  task reaches it with `--host NAME`.
- A remote machine: bare metal, an instance of a cloud, or a guest of
  another host. `~/.ssh/guests.conf` reaches it as it reaches a guest,
  and it shares no file with the host.
- The host itself, which a task names `.host`.

`--host` carries the bus of the machine's service manager over ssh and
nothing else. The manager resolves every path of a unit on its own
file system. A unit of `tasks/common/unit` names these:

- the tree, as the unit's working directory;
- `build/logs/` of the tree, for the two output files;
- the tool, by its name on the machine's `PATH`, or a suite under
  `~/.local/lib`;
- a file of the checkout, as `tasks/kernel/files/efi-stub`;
- the records, which krecord writes under `XDG_STATE_HOME`.

A guest of the host has them all at the host's paths. A remote machine
has none of them, so a task that runs a tool there has two things to
get past: the right to start a unit, and the files.

Measured on a remote machine with systemd 260, reached as the
developer:

- `systemctl --host` answers every question. The `is-active` tasks of
  `tasks/qemu-system` and `tasks/blktests` work unchanged.
- `systemd-run --host` is refused: starting a unit asks polkit for
  `org.freedesktop.systemd1.manage-units`, which an administrator
  alone has.
- `--host` with `--user` is refused by the client, in systemd 262 too
  (`bus_connect_transport()`), so no setting reaches a remote user
  manager.

### Right to start a unit

A task acts as root in a machine under test, and never on the host
(principle 1). The machine's administrator grants it once, by hand, in
one of two ways:

- Root's `authorized_keys` takes the developer's key, as a guest's
  does, and the machine's entry in `~/.ssh/guests.conf` says
  `User root`.
- A polkit rule gives `manage-units` to a group the developer is in,
  and the login stays the developer's. systemd hands polkit the unit's
  name and the verb, so the rule can match them.

The two grant the same thing. A unit of the system manager runs any
command as root, and the caller picks the unit's name, so a rule that
matches names limits nothing. The rule is preferred where root's login
over ssh is closed.

An unprivileged unit of a remote machine is a unit of the developer's
manager there. Only a task started on that machine reaches it, with
`--host .host`, and the manager outlives the login where
`loginctl enable-linger` is set, which polkit allows a developer for
their own account.

### Files of a remote machine

No task copies a tree, a build or a tool to a machine (principle 2),
and no task changes for a remote one. The machine gets its files in
one of two ways:

- The host's paths are mounted on the machine, from a file system both
  reach. `--host NAME` then works as for a guest, the engine stays
  on the host, and the logs and records are written where `record`
  reads them. A kernel that crashes the machine takes no engine with
  it. Each build and each test's output crosses the network.
- The machine is a host (5). It holds a checkout, the tools and the
  tree, the workflow runs there, and its tasks take `--host .host`,
  as `fio-host` does. The engine sends the workflow: a Dagu worker on
  the machine takes the steps whose workflow asks for its labels, or
  the developer starts Dagu there over ssh. A crash of the kernel
  under test ends the engine with the step, and the records stay on
  the machine.

### Ansible in kdevops

kdevops treats a guest and an instance of a cloud alike, because its
one layer assumes nothing shared and brings everything itself:

- An inventory names each machine, and every play connects to each
  with ssh. `~/.ssh/guests.conf` is that inventory here, read by ssh
  alone.
- A play becomes root on each machine. Here that is root's key or the
  polkit rule, granted once and outside a run.
- Ansible copies a module to the machine for each task and runs it
  there. Here the unit names a tool already on the machine, and the
  log holds its command line (principle 5).
- A role clones and builds the tree on each machine, or builds on the
  host and shares the build over 9p, which only a guest of the host
  can mount. It installs the packages a suite needs. Here the
  developer gives the tree and the distribution gives the tools.
- A role fetches the results to the host. Nothing does that here.

What kdevops gains is one playbook for every kind of machine. It pays
with a run that acts as root wherever it connects, installs what it
needs, and leaves no line a developer can run again.

## 7. Open

- No runner exists. Its setup workflow would install packages, add the
  developer to groups and enable lingering, which principle 1 forbids
  on a host: "No task or script runs, wraps or prints it". The
  principle has to name the runner as the exception before a task of
  that kind is written, and say what marks a machine as one. A file
  that only an administrator can write, as `/etc/kdevops-ng/runner`,
  would let a setup task refuse any other machine.
- How the setup warns is undecided. One form is an input the workflow
  refuses to run without, whose description says the workflow acts as
  root and must never run on a machine a person works on.
- Whether the setup installs the suites and the check tools too is
  undecided. Today the developer builds each from a tree and installs
  it under `~/.local`, as root's files are never touched. A runner
  could keep that and automate only what needs root.
- No workflow installs a kernel on a runner and restarts it. The task
  exists (`tasks/kernel/install --host .host`). What follows a
  restart is missing: the engine dies with the machine, so the run has
  to continue from another machine or from a unit that starts at boot.
- No engine sends a workflow to a second machine, so controller and
  host are one machine in every run. Dagu's configuration names no
  worker, and nothing carries a tree, a build or the records between
  machines (5 and 6).
- No suite has run on a remote machine. Which of the two ways of
  section 6 a suite takes there is undecided: the mount keeps the
  engine away from the kernel under test, and the host's way needs
  nothing shared.
- `record` reads a machine's QEMU and its console, and
  `tasks/qemu-system` resets it. A bare-metal machine has neither.
- No page lists the polkit rule or the key among what an administrator
  sets up, and the rule has not been tried.
