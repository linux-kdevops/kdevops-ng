# SPDX-License-Identifier: copyleft-next-0.3.1
#
# Build toolchain package sets, shared by the controller NixOS module and the
# build devShells so a control node and an any-host shell agree on versions.
{ pkgs }:
{
  # Kernel + Kconfig toolchain a kernel tree's make / `make *config` needs
  # beyond stdenv.
  kernel = with pkgs; [
    ncurses
    pkg-config
    gcc
    gnumake
    bison
    flex
    bc
    perl
    openssl
    elfutils
    pahole
    binutils # readelf/objdump/nm/strings for inspecting build artifacts
    patchelf
    cpio
    kmod
    # scripts/Makefile.lib runs lzop, lz4 and zstd, under the names the
    # top-level Makefile gives them, for the matching CONFIG_KERNEL_*
    # compression; stdenv already brings gzip, bzip2 and xz.
    lz4
    lzop
    zstd
    rsync
    hostname
  ];

  # Controller orchestration / provisioning tools.
  orchestration = with pkgs; [
    ansible
    git
    qemu-utils
    virtiofsd
    python3
    python3Packages.pyyaml
    python3Packages.jinja2
  ];

  # Multi-toolchain build matrix (gcc AND clang AND rust AND sparse),
  # selected per build via make flags (LLVM=1, C=1) / CONFIG_RUST.
  matrixExtras = with pkgs; [
    clang
    lld
    llvm # llvm-objcopy/ar/nm/... so an LLVM=1 build is self-contained
    rustc
    rust-bindgen
    rustfmt
    sparse
  ];

  # The checkers the kernel's pre-submission documentation names beyond what
  # a build needs (Documentation/process/submit-checklist.rst,
  # Documentation/dev-tools/, Documentation/rust/).
  kernelChecks = with pkgs; [
    clippy # make CLIPPY=1
    coccinelle # make coccicheck
    graphviz # make htmldocs draws the docs' figures with dot
    which # scripts/coccicheck finds spatch with it
    # `spatch` compiles the script:ocaml rules against its own interfaces,
    # so the compiler must be the OCaml Nixpkgs builds Coccinelle with.
    ocaml-ng.ocamlPackages_4_14.ocaml
    ocaml-ng.ocamlPackages_4_14.findlib
    libabigail # scripts/check-uapi.sh runs abidiff
    smatch # make C=2 CHECK=smatch
    (python3.withPackages (
      ps: with ps; [
        # make htmldocs; Documentation/sphinx/requirements.txt
        alabaster
        sphinx
        pyyaml
        # scripts/spdxcheck.py, which checkpatch.pl runs on each SPDX tag
        ply
        gitpython
        # checkpatch.pl --codespell finds the dictionary by importing it.
        (toPythonModule codespell)
      ]
    ))
  ];
}
