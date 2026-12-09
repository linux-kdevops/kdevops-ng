<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Nix pins

`flake.lock` holds the commit of every input, so nothing a host with
Nix runs changes until someone runs `nix flake update` and commits the
lock. The branch an input names in `flake.nix` decides only how far
that update moves it. This page holds which input pins what, and when
each one moves.

## 1. Release branches of nixpkgs

Each nixpkgs input names a release branch, `nixos-YY.MM`, and none
names `nixos-unstable`. A release branch takes backported fixes only,
so an update of the lock is a small step. `nixos-unstable` moves glibc,
systemd and the compiler with every update, and a result that changed
after one cannot be told from a regression of the kernel under test.

What a test needs newer than the release is named one package at a
time (3), not taken with the whole of nixpkgs.

## 2. Inputs and their pins

- `nixpkgs` pins the tools of the shell that `tasks/nix/develop`
  opens: dagu's dependencies, QEMU, the clients of systemd, the
  checkers.
- `nixpkgs-knix` pins what knix builds: the guest's system, and the
  toolchains and checkers of the kernel and of QEMU that the shell
  takes from knix's own shells. knix follows it, and knix's `flake.nix`
  names the same release, because its modules and overlays are written
  against one release.
- knix's `nixpkgs-unstable` pins `pkgsUnstable`, for a package whose
  version in the release is too old to use. No package of the guest
  comes from it.
- `kresults` pins krecord, and follows `nixpkgs`.
- A `NAME-src` input and `host` pin nothing: each build names a tree or
  a directory of the developer for them.

`nixpkgs` and `nixpkgs-knix` name the same release and are two inputs,
so one command moves the shell and another the guest. With one input a
change in a record after an update could come from either.

## 3. Guest tools newer than the release

fio, xfsprogs, xfstests and blktests in the guest are newer than the
release has them. Each has an overlay in `vendor/knix/overlays` or a
package in `vendor/knix/pkgs` that names the upstream commit or tag it
builds. A tree given to `tasks/knix/closure-tree` goes past that, for
one build.

## 4. Updates

No update is scheduled, and no workflow runs one. Each is a commit of
its own that holds the lock, or the lock and the one line of
`flake.nix`, and nothing else.

- The shell: `nix flake update nixpkgs`, for a fix a tool needs.
  Then `nix flake check`, and a build and a check of a kernel in the
  shell.
- The guest: `nix flake update nixpkgs-knix`, and the same command for
  `nixpkgs` in `vendor/knix`, as a commit there. Then
  `tasks/knix/closure` and a guest that boots and runs a job. A record
  names each tool by its path in the store, so a run before the update
  and one after show as runs whose tools differ (`designs/suites.md`).
- A tool of the guest: the commit its overlay names, as a commit in
  `vendor/knix`.
- krecord: `nix flake update kresults`, once kresults has the commit.
- A new release, each May and November: the branch in `flake.nix`, one
  input at a time, knix first. A release removes options and takes
  patches that an overlay carried, so the commit in `vendor/knix`
  drops what the release now has. nixpkgs ends the fixes of the old
  release about a month after the new one.

## 5. Rust library sources

kbuild reads the Rust library's sources under the compiler's sysroot,
where rustup keeps them. nixpkgs' `rustc` has none there. knix's
`rustc` (`vendor/knix/lib/toolchain.nix`) is that compiler wrapped with
a sysroot that links the compiler's `lib/` and holds the sources at
`lib/rustlib/src/rust/library`.

- No shell exports `RUST_LIB_SRC`. The variable says where Nix keeps
  the sources, and not what to build, and a systemd unit started from
  a shell does not get it (`designs/units.md`, 3).
- The wrapper adds its sysroot only where the caller names none, so
  kbuild's own `--sysroot` for `core` still holds.
- With `RUST_LIB_SRC` unset, a v7.4-rc4 kernel with `CONFIG_RUST=y`
  builds `rust/core.o` and `rust/kernel.o` under `LLVM=1`, and the
  `rust-analyzer` and `CLIPPY=1` targets pass.
