# SPDX-License-Identifier: copyleft-next-0.3.1
{
  description = "kdevops-ng: Linux kernel development and test automation";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs =
    { self, nixpkgs, ... }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
      # Sphinx with what docs/conf.py loads.
      docsPython =
        pkgs:
        pkgs.python3.withPackages (ps: [
          ps.sphinx
          ps.sphinx-autobuild
          ps.sphinx-copybutton
          ps.sphinx-design
          ps.pydata-sphinx-theme
        ]);
      # Under LLVM=1 kbuild compiles the kernel with -nostdinc, which leaves
      # the wrapper's -nostdlibinc unused, an error with kbuild's -Werror.
      # Clang reports no flag between the two markers as unused.
      clang =
        pkgs:
        pkgs.clang.overrideAttrs (old: {
          postFixup = old.postFixup + ''
            substituteInPlace $out/nix-support/cc-cflags --replace-fail \
              -nostdlibinc \
              "--start-no-unused-arguments -nostdlibinc --end-no-unused-arguments"
          '';
        });
      # What the checks run (docs/contributing/index.rst).
      checkers = pkgs: [
        pkgs.git
        pkgs.python3
        pkgs.shellcheck
        pkgs.shfmt
        pkgs.black
        pkgs.ruff
        pkgs.pyright
        pkgs.python3Packages.doc8
        pkgs.markdownlint-cli2
        (docsPython pkgs)
      ];
    in
    {
      packages = forAllSystems (pkgs: {
        dagu = pkgs.callPackage ./nix/dagu/package.nix { };
      });

      devShells = forAllSystems (pkgs: {
        # Every tool the pages list by another distribution's packages.
        default = pkgs.mkShell {
          packages = checkers pkgs ++ [
            # What runs the workflows (docs/engines/dagu.rst).
            self.packages.${pkgs.stdenv.hostPlatform.system}.dagu
            # What keeps vendor/ in step with upstream
            # (docs/contributing/vendor.rst).
            pkgs.git-subrepo
            pkgs.gnumake
            pkgs.bc
            # What the b4 tasks run (docs/tasks/b4.rst).
            pkgs.b4
            pkgs.gnupg
            # What the libguestfs tasks fetch, check and build a disk with
            # (docs/tasks/libguestfs.rst). nixpkgs has neither Ubuntu's
            # keyring nor distribution-gpg-keys, so the host provides them.
            pkgs.curl
            pkgs.qemu-utils
            pkgs.guestfs-tools
            pkgs.openssh
            pkgs.dracut
            # What tasks/fio/record reads fio's JSON with, and what a
            # record reads an NVMe device with (docs/tasks/fio.rst).
            pkgs.jq
            pkgs.nvme-cli
            # What builds lorefetch (docs/tasks/lorefetch.rst).
            pkgs.go
            # What builds QEMU and smatch from their trees
            # (docs/tasks/qemu.rst, docs/tasks/smatch.rst).
            pkgs.meson
            pkgs.ninja
            pkgs.pkg-config
            # What C=1 and the smatch check run (docs/tasks/kernel.rst).
            pkgs.sparse
            pkgs.smatch
            pkgs.bison
            pkgs.flex
            # depmod, for modules_install.
            pkgs.kmod
            pkgs.perl
            # What a kernel with Rust and its checks take.
            pkgs.cargo
            pkgs.rustc
            pkgs.rust-bindgen
            pkgs.rustfmt
            pkgs.clippy
            # What make runs under LLVM=1.
            (clang pkgs)
            pkgs.lld
            pkgs.llvm
            # What the checks of tasks/kernel run: clang-tidy and abidiff.
            # nixpkgs marks coccinelle broken, for its pcre binding.
            pkgs.clang-tools
            pkgs.libabigail
          ];
          # kbuild's host programs link against the first two, QEMU
          # against glib and pixman, smatch against sqlite and fio against
          # libaio and zlib.
          buildInputs = [
            pkgs.elfutils
            pkgs.openssl
            pkgs.glib
            pkgs.pixman
            pkgs.sqlite
            pkgs.libaio
            pkgs.zlib
          ];
          # The kernel sets the flags it is built with itself.
          hardeningDisable = [ "all" ];
          # kbuild reads the Rust standard library's sources from here.
          RUST_LIB_SRC = "${pkgs.rustPlatform.rustLibSrc}";
        };
      });

      checks = forAllSystems (pkgs: {
        lint =
          pkgs.runCommand "kdevops-ng-lint"
            {
              nativeBuildInputs = checkers pkgs;
            }
            ''
              cd ${./.}
              shellcheck --external-sources --source-path=SCRIPTDIR \
                scripts/check-style.sh scripts/commit-msg scripts/docs scripts/serve \
                scripts/check-profiles.sh \
                $(find tasks engines -type f ! -path '*/files/*' ! -name '*.yaml')
              shfmt --diff scripts/check-style.sh scripts/commit-msg scripts/docs \
                scripts/serve scripts/check-profiles.sh tasks engines
              black --check scripts tests docs/conf.py
              ruff check --no-cache scripts tests
              HOME=$TMPDIR pyright
              doc8 docs
              markdownlint-cli2 '**/*.md'
              # Through bash: no build sandbox has the /usr/bin/env of the
              # script's shebang.
              bash scripts/check-profiles.sh
              touch $out
            '';

        tests =
          pkgs.runCommand "kdevops-ng-tests"
            {
              nativeBuildInputs = [
                pkgs.git
                # What engines/dagu/facts writes a list with.
                pkgs.jq
                pkgs.python3
              ];
            }
            ''
              cd ${./.}
              python3 -m unittest discover --start-directory tests
              touch $out
            '';

        # Sphinx with its warnings as errors, as scripts/docs runs it.
        docs =
          pkgs.runCommand "kdevops-ng-docs"
            {
              nativeBuildInputs = [ (docsPython pkgs) ];
            }
            ''
              sphinx-build --fail-on-warning --builder html ${./.}/docs $out
            '';
      });

      formatter = forAllSystems (pkgs: pkgs.nixfmt);
    };
}
