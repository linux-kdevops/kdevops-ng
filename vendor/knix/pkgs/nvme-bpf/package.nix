# SPDX-License-Identifier: copyleft-next-0.3.1
#
# nvme-bpf: NVMe driver latency and command tracing at the nvme
# tracepoints.
#
# `nvme_latency` accumulates in-kernel latency histograms per
# controller, opcode and size class: it times `nvme_setup_cmd` to
# `nvme_complete_rq` by keying a hash on the command's own identity
# (controller, queue, command id) rather than the request pointer, so
# it also covers commands the block layer never sees.
# `nvme_latency_web` serves the snapshots it exports as a dashboard,
# without root. `nvme_trace` prints one line per submission and
# completion queue entry.
#
# Upstream builds with Bazel, which needs the Bazel Central Registry
# at build time and so cannot run in the Nix sandbox. The build is
# small enough to spell out here instead: two BPF objects per tool
# (the plain one and the `-DVLOG` variant each tool's loader embeds),
# their skeletons, the dashboard's embedded web assets, and one C++
# link per binary. Two consequences of dropping
# Bazel are visible below. libbpf comes from nixpkgs rather than the
# repository's `bpftool` submodule, which is not in the source
# tarball. And Abseil is linked from its shared libraries directly,
# because the upstream dependency list is per Bazel target and has no
# pkg-config or CMake equivalent; `--as-needed` keeps only what each
# binary actually calls.
#
# The BPF programs need the nvme_core module's tracepoint context
# types, which upstream dumps from a running kernel's BTF. There is
# none in a builder, so the CO-RE header is assembled from the
# vmlinux.h the libbpf-tools package pins plus the module types in
# nvme-bpf-nvme-core-types.h next to this recipe.
#
# Source: https://github.com/mogoreanu/nvme_bpf
{
  lib,
  stdenv,
  fetchFromGitHub,
  llvmPackages,
  bpftools,
  libbpf,
  abseil-cpp,
  elfutils,
  zlib,
  libbpf-tools,
}:

stdenv.mkDerivation (finalAttrs: {
  pname = "nvme-bpf";
  version = "0-unstable-2026-10-22";

  src = fetchFromGitHub {
    owner = "mogoreanu";
    repo = "nvme_bpf";
    rev = "2b2b344d16212f5e313fcbca0865b6c87bd38263";
    hash = "sha256-AaBG37YuvpWTPrwbVf6BXnK49Ns1mSUx8Jh7PWN3CuU=";
  };

  nativeBuildInputs = [
    llvmPackages.clang
    bpftools
  ];

  buildInputs = [
    libbpf
    abseil-cpp
    elfutils
    zlib
  ];

  hardeningDisable = [
    "zerocallusedregs"
    "stackprotector"
  ];

  postPatch = ''
    cat ${libbpf-tools.src}/libbpf-tools/x86/vmlinux.h \
      ${./nvme-bpf-nvme-core-types.h} > nvme_core_gen.h
  '';

  buildPhase = ''
    runHook preBuild

    bpf() {
      clang -g -O2 -target bpf -D__TARGET_ARCH_x86 "''${@:3}" \
        -I. -I${libbpf}/include -c $1 -o $2
    }
    bpf nvme_latency/nvme_latency.bpf.c nvme_latency/nvme_latency.bpf.o
    bpf nvme_latency/nvme_latency.bpf.c nvme_latency/nvme_latency_vlog.bpf.o -DVLOG
    bpf nvme_trace.bpf.c nvme_trace.bpf.o
    bpf nvme_trace.bpf.c nvme_trace_vlog.bpf.o -DVLOG

    # Skeleton header names are the loaders' #includes, and the plain
    # nvme_trace one does not follow the pattern of the other three.
    bpftool gen skeleton nvme_latency/nvme_latency.bpf.o > nvme_latency/nvme_latency_bpf.skel.h
    bpftool gen skeleton nvme_latency/nvme_latency_vlog.bpf.o > nvme_latency/nvme_latency_vlog_bpf.skel.h
    bpftool gen skeleton nvme_trace.bpf.o > nvme_trace.skel.h
    bpftool gen skeleton nvme_trace_vlog.bpf.o > nvme_trace_vlog_bpf.skel.h

    sh nvme_latency/embed_web_assets.sh nvme_latency/web_assets.cc \
      nvme_latency/web/index.html nvme_latency/web/app.css nvme_latency/web/app.js

    absl_libs=""
    for lib in ${abseil-cpp}/lib/libabsl_*.so; do
      absl_libs="$absl_libs -l$(basename $lib .so | cut --characters=4-)"
    done
    cxx() {
      $CXX -std=c++20 -O2 -Wno-packed-bitfield-compat -I. "$@" \
        -Wl,--as-needed $absl_libs -lbpf -lelf -lz
    }
    latency="nvme_latency/fake_latency_source.cc nvme_latency/latency_json.cc
      nvme_latency/latency_store.cc nvme_latency/snapshot_file.cc nvme_strings.cc"
    cxx nvme_latency/nvme_latency.cc nvme_latency/bpf_latency_source.cc \
      histogram.cc $latency -o nvme_latency/nvme_latency
    cxx nvme_latency/nvme_latency_web.cc nvme_latency/http_server.cc \
      nvme_latency/web_assets.cc $latency -o nvme_latency/nvme_latency_web
    cxx nvme_trace.cc nvme_strings.cc -o nvme_trace

    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall
    install -D --mode=755 --target-directory=$out/bin \
      nvme_latency/nvme_latency nvme_latency/nvme_latency_web nvme_trace
    runHook postInstall
  '';

  meta = {
    description = "NVMe latency histograms and command tracing at the nvme tracepoints";
    homepage = "https://github.com/mogoreanu/nvme_bpf";
    # Repository LICENSE; the BPF programs declare
    # SEC("license") = "Dual BSD/GPL" to the kernel.
    license = lib.licenses.asl20;
    mainProgram = "nvme_latency";
    platforms = lib.platforms.linux;
    maintainers = [ ];
  };
})
