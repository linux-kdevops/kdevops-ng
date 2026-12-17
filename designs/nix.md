<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Nix pins

Each `flake.lock` holds the commit of every input of the flake beside
it, so nothing a host with Nix runs changes until someone runs
`nix flake update` and commits the lock. The branch an input names in
`flake.nix` decides only how far that update moves it. This page holds
which input pins what, and when each one moves.

## 1. Release branches of nixpkgs

Each nixpkgs input names a release branch, `nixos-YY.MM`, and none
names `nixos-unstable`. A release branch takes backported fixes only,
so an update of the lock is a small step. `nixos-unstable` moves glibc,
systemd and the compiler with every update, and a result that changed
after one cannot be told from a regression of the kernel under test.

What a test needs newer than the release is named one package at a
time (3), not taken with the whole of nixpkgs.

## 2. Inputs and their pins

The flake at the top of the checkout holds the shell that
`tasks/nix/develop` opens, dagu and the checks. Its inputs:

- `nixpkgs` pins the tools of the shell: dagu's dependencies, QEMU,
  the clients of systemd, the checkers.
- `nixpkgs-knix` pins the toolchains and checkers of the kernel and of
  QEMU that the shell takes from knix's own shells.
- `kresults` pins krecord, and follows `nixpkgs`.

The flake in `tasks/knix/files` holds the systems that
`tasks/knix/closure` builds. Its inputs:

- `nixpkgs` pins the guest's system.
- A `NAME-src` input and `host` pin nothing: each build names a tree or
  a directory of the developer for them.

The flake in `tasks/nix/files` holds the systems that
`tasks/nix/closure` builds. Its one input is `nixpkgs`.

knix follows `nixpkgs-knix` in the top flake and `nixpkgs` in the flake
in `tasks/knix/files`. knix's `flake.nix` names the same release as
those two inputs, because its modules and overlays are written against
one release. The locks of those two flakes hold knix's
`nixpkgs-unstable` input. That input pins `pkgsUnstable`, for a package
whose version in the release is too old to use. No package of the guest
comes from it.

A system's flake is in the `files/` of the tasks that build it and has
a lock of its own. `tasks/knix/files/shape` lists the flake and the
lock in `tasks/knix/files`, so a tool added to the shell leaves a
machine's shape as it was.

Each nixpkgs input names the same release. The shell's tools, the
shell's toolchains and each guest's system have a nixpkgs input of
their own, so one command moves one of them and leaves the others.
With one input, a change in a record after an update could come from
any of them.

## 3. Guest tools newer than the release

fio, xfsprogs, xfstests and blktests in the guest are newer than the
release has them. Each has an overlay in `vendor/knix/overlays` or a
package in `vendor/knix/pkgs` that names the upstream commit or tag it
builds. A tree given to `tasks/knix/closure-tree` goes past that, for
one build.

## 4. vLLM with CUDA

vLLM comes from `nixos-unstable` (`vendor/knix/flake.nix`), where
nixpkgs marks its CUDA build broken. `vendor/knix/pkgs/vllm/package.nix`
lifts the mark and holds what the build needs. An update of
`nixpkgs-unstable` checks each one, and drops it once the build passes
without it:

- flash-attention gets the CUTLASS that it pins as a submodule, without
  the patch nixpkgs has for the newer one. That commit of CUTLASS moves
  with the commit of flash-attention.
- DeepGEMM is built from a copy of its tree.
- QuACK is in vLLM's Python environment. vLLM imports it as any model
  warms up on a GPU, and nixpkgs removes it from the requirements.
- `vendor/knix/overlays/nccl.nix` holds the hash of NCCL's archive for
  one version. nixpkgs' commit 2eb0827ef08f fetches that archive in a way
  that keeps its hash, so the overlay goes with the first pin that has
  it.

The `vllm` package is a wrapper and the units over that build, which
takes an hour. What changes often goes in the wrapper or a unit, where
it costs no build of vLLM.

### CUDA release

A driver compiles the PTX of no `nvcc` newer than its own release, and
flash-attention ships its FA2 kernels as PTX for every GPU newer than
compute capability 8.0. A stack built with a newer CUDA than the driver
takes therefore loads, and fails at the first kernel with "the provided
PTX was compiled with an unsupported toolchain".

So the whole CUDA package set is built with one release, the one the
host's driver takes, which `nvidia-smi` prints as "CUDA Version".
`config.cudaVersion` names it (`vendor/knix/overlays/cuda-version.nix`),
through `cudaVersion` of `legacyPackages.<system>.cuda`, the option
`knix.gpu.cudaVersion`, or `--cuda-version` of `tasks/knix/build/vllm`. Without
it nixpkgs builds with its newest.

Below 13.5 the overlay takes `cuda-core` and `nccl4py` out of FlashInfer:
`cuda-core` 1.3.0 builds with no `cuda-bindings` older than 13.5.0, and
FlashInfer imports both only to talk between GPUs. A host with more than
one GPU and an older CUDA needs an older `cuda-core` first.

NVIDIA's tables are the authority, not a forum:

- which driver branch each CUDA release needs: "CUDA Toolkit and
  Corresponding Driver Versions" in
  <https://docs.nvidia.com/cuda/cuda-toolkit-release-notes/>;
- which driver and CUDA a DGX Spark runs:
  <https://docs.nvidia.com/dgx/dgx-spark/release-notes.html>.

| CUDA | Driver branch |
|------|---------------|
| 13.0 | R580          |
| 13.1 | R590          |
| 13.2 | R595          |
| 13.3 | R610          |
| 13.4 | R615          |
| 13.5 | R620          |

The stacks to build for, each as the vendor ships the host:

| Host      | System     | Driver | CUDA | Capability |
|-----------|------------|--------|------|------------|
| DGX Spark | DGX OS 7   | R580   | 13.0 | 12.1       |

A host moves to a newer CUDA when its vendor's release notes list a
driver of that branch, not before: DGX OS 7 offers a Spark no branch
above R580.

### Host requirements

Only the driver. The package holds the rest:

- `CUDA_HOME` defaults, in the wrapper, to the tree nixpkgs' FlashInfer
  gives for it (`flashinfer-python.cudaHome`): FlashInfer compiles its
  kernels as a model first uses them, with that tree's `nvcc` and
  headers and the compiler of the wrapper's `PATH`. An `nvcc` of the
  host is of another release and refuses that compiler.
- The driver's libraries are found at `/run/opengl-driver/lib`, where
  every CUDA program of nixpkgs looks for them. A host that is not
  NixOS has none there: its administrator makes that path a link to a
  directory of links to the host's `libcuda.so*` and `libnvidia*.so*`,
  and to nothing else of the host's library directory. The wrapper
  ends `LD_LIBRARY_PATH` with that path: the host's `libcuda` opens
  `libnvidia-ptxjitcompiler.so.1` by name, and a process of Nix reads
  no loader cache of the host. `cuda-bindings` needs the path itself,
  since it opens `/run/opengl-driver/lib/libcuda.so.1` by that name as
  LMCache shares the KV cache with its server.
- `libdw.so`, which DeepGEMM opens to print the stack of a kernel that
  fails. Without it the trace is shorter.

LMCache from 0.5.8 has no engine inside vLLM: the cache is in a server
of its own, which `LMCacheMPConnector` reaches. The connector starts
that server (`lmcache.mp.autostart`), so it runs in vLLM's unit, stops
with it, and its memory counts in the unit's. It starts the server with
the bare interpreter, which finds LMCache by the `PYTHONPATH` of the
wrapper and by nothing else.

The units listen on 127.0.0.1 alone. The readiness unit asks the port,
not the server, so another server on that port answers for one that
died: a host frees the port first.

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

## 6. Updates

No update is scheduled, and no workflow runs one. Each is a commit of
its own that holds one lock, or that lock and the one line of the
`flake.nix` beside it, and nothing else.

- The shell: `nix flake update nixpkgs`, for a fix a tool needs, or
  `nix flake update nixpkgs-knix`, for a fix a toolchain needs. Then
  `nix flake check`, and a build and a check of a kernel in the shell.
- The guest: `nix flake update nixpkgs --flake ./tasks/knix/files`, and
  `nix flake update nixpkgs` in `vendor/knix`, as a commit there. Then
  `tasks/knix/closure` and a guest that boots and runs a job. A record
  names each tool by its path in the store, so a run before the update
  and one after show as runs whose tools differ (`designs/suites.md`).
- The guest of nixpkgs alone:
  `nix flake update nixpkgs --flake ./tasks/nix/files`. Then
  `tasks/nix/closure` and a guest that boots.
- A tool of the guest: the commit its overlay names, as a commit in
  `vendor/knix`.
- krecord: `nix flake update kresults`, once kresults has the commit.
- A new release, each May and November: the branch in each `flake.nix`,
  one input at a time, knix first. A release removes options and takes
  patches that an overlay carried, so the commit in `vendor/knix`
  drops what the release now has. nixpkgs ends the fixes of the old
  release about a month after the new one.
