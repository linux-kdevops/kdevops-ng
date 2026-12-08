# SPDX-License-Identifier: copyleft-next-0.3.1
#
# Build toolchain package sets, shared by the controller NixOS module and the
# build devShells so a control node and an any-host shell agree on versions.
{ pkgs }:
let
  inherit (pkgs) lib;
  # What a shell hands the compiler wrapper and pkg-config for libs, and
  # for the libraries they propagate, in NIX_CFLAGS_COMPILE, NIX_LDFLAGS
  # and PKG_CONFIG_PATH, as a build that takes them sees it. A systemd
  # unit started from the shell, and a NixOS system's PATH, have none of
  # those variables, so the wrappers below read these files instead.
  # -idirafter puts the headers behind a tree's own, as the kernel's; the
  # seed and the paths of $out are this build's own.
  flagsOf =
    libs:
    pkgs.runCommandCC "build-flags"
      {
        buildInputs = libs;
        nativeBuildInputs = [ pkgs.pkg-config ];
      }
      ''
        mkdir $out
        sed --expression 's/-isystem /-idirafter /g' \
          --expression 's/-frandom-seed=[^ ]*//' <<<"$NIX_CFLAGS_COMPILE" >$out/cflags
        sed --expression "s|-rpath $out/lib||" --expression "s|-L$out/lib||" \
          <<<"$NIX_LDFLAGS" >$out/ldflags
        echo "$PKG_CONFIG_PATH" >$out/pkg-config-path
      '';
  withLibs =
    libs: cc:
    cc.overrideAttrs (old: {
      postFixup = old.postFixup + ''
        cat ${flagsOf libs}/cflags >>$out/nix-support/cc-cflags
        cat ${flagsOf libs}/ldflags >>$out/nix-support/cc-ldflags
      '';
    });
  pkgConfigWith =
    libs:
    pkgs.writeShellScriptBin "pkg-config" ''
      export PKG_CONFIG_PATH=''${PKG_CONFIG_PATH:+$PKG_CONFIG_PATH:}$(<${flagsOf libs}/pkg-config-path)
      exec ${pkgs.pkg-config-unwrapped}/bin/pkg-config "$@"
    '';
  # The libraries kbuild's host programs link: objtool and gendwarfksyms
  # libelf and libdw, extract-cert and sign-file libcrypto, menuconfig
  # ncurses.
  hostLibs = [
    pkgs.ncurses
    pkgs.elfutils
    pkgs.openssl
    pkgs.zlib
  ];
  # nixpkgs' QEMU's, and json-c and cmocka, which the libvfio-user
  # subproject of --enable-vfio-user-server needs and nixpkgs, which
  # leaves the server off, does not list.
  qemuLibs =
    hostLibs
    ++ pkgs.qemu.buildInputs
    ++ [
      pkgs.json_c
      pkgs.cmocka
    ];
  # Under LLVM=1 kbuild compiles the kernel with -nostdinc, which leaves
  # the wrapper's -nostdlibinc unused, an error with kbuild's -Werror.
  # Clang reports no flag between the two markers as unused.
  clang = withLibs hostLibs (
    pkgs.clang.overrideAttrs (old: {
      postFixup = old.postFixup + ''
        substituteInPlace $out/nix-support/cc-cflags --replace-fail \
          -nostdlibinc \
          "--start-no-unused-arguments -nostdlibinc --end-no-unused-arguments"
      '';
    })
  );
  # bindgen's wrapper passes it the flags of the clang it names, which
  # kbuild's -nostdinc leaves unused as well.
  rust-bindgen = pkgs.rust-bindgen.override {
    rust-bindgen-unwrapped = pkgs.rust-bindgen-unwrapped.overrideAttrs (old: {
      passthru = old.passthru // {
        inherit clang;
      };
    });
  };
  # kbuild reads the Rust library's sources under the compiler's sysroot,
  # where rustup keeps them. nixpkgs' rustc has none there, and a systemd
  # unit started from a shell gets no RUST_LIB_SRC to name them.
  rustc = pkgs.wrapRustcWith {
    rustc-unwrapped = pkgs.rustc.unwrapped;
    sysroot = pkgs.runCommand "rustc-sysroot-${pkgs.rustc.version}" { } ''
      mkdir --parents $out/lib/rustlib/src/rust
      ${pkgs.lndir}/bin/lndir -silent ${pkgs.rustc.unwrapped}/lib $out/lib
      ln --symbolic ${pkgs.rustPlatform.rustLibSrc} $out/lib/rustlib/src/rust/library
    '';
  };
in
{
  # What QEMU's configure and make run, with a gcc and a pkg-config that
  # find its libraries and kbuild's: a shell that puts these ahead of the
  # kernel set builds both trees.
  qemu = [
    (pkgConfigWith qemuLibs)
    (withLibs qemuLibs pkgs.gcc)
    # configure's mkvenv installs the tree's Meson wheel with the first
    # four, and the docs take sphinx and its theme.
    (pkgs.python3.withPackages (
      ps: with ps; [
        setuptools
        wheel
        pip
        distlib
        sphinx
        sphinx-rtd-theme
      ]
    ))
  ]
  ++ (with pkgs; [
    meson
    ninja
    flex
    bison
    perl
    dtc
    glib
  ]);
  # Kernel + Kconfig toolchain a kernel tree's make / `make *config` needs
  # beyond stdenv.
  kernel = with pkgs; [
    ncurses
    (pkgConfigWith hostLibs)
    (withLibs hostLibs gcc)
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
