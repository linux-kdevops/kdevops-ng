<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Roles of a machine

A run involves up to three machines, and each has one role in it. The
role says what runs on the machine and who may act as root there. A
role belongs to a run and not to the hardware: one laptop is controller
and host at once, which is how every run works today.

## 1. Roles

- Controller. The machine a developer starts a run from. It holds the
  engine that receives the run and sends each workflow to a host. It
  needs no checkout of a Linux tree, no KVM and no systemd, so a laptop
  of another operating system can be one.
- Host. The machine that runs the tasks of a workflow, as the developer
  and on the developer's service manager (principle 1). It holds the
  checkout, the tools, the trees and the records. It may run guests.
- Machine under test. The machine that boots the kernel under test,
  which a task names with `--machine`. It is one of two kinds:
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
  it, restarts it, and runs a suite on it with `--machine .host`.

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
  that once (`designs/guests.md`, 8b).
- A runner is prepared by a workflow that runs as root, and by no
  other. Once prepared, it is a host, and no later workflow acts as
  root on it outside a suite's unit.

## 4. Tasks, units and workflows by role

A task does not know its role. It runs where it is started, and
`--machine` names what it works on: a guest's name, or `.host` for the
machine it runs on (`designs/guests.md`, 8a). The same file therefore
serves a host, a guest and a runner.

A unit runs the tool. On a host it is a unit of the developer's
manager. In a machine under test it is a unit of the system manager,
which `tasks/common/manager` picks from the name.

A workflow belongs to an engine, and the engine picks the host that
runs it (E4). A controller that is not the host needs an engine that
sends a workflow to another machine, as Dagu does with a worker.

## 5. Open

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
  exists (`tasks/kernel/install --machine .host`). What follows a
  restart is missing: the engine dies with the machine, so the run has
  to continue from another machine or from a unit that starts at boot.
- No engine sends a workflow to a second machine, so controller and
  host are one machine in every run. Dagu's configuration names no
  worker, and nothing carries a tree, a build or the records between
  machines (`designs/guests.md`, 8a and 8b).
- A bare-metal machine has no console that `record` reads and no reset
  that `tasks/qemu-system` gives a guest.
