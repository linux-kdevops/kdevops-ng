# SPDX-License-Identifier: copyleft-next-0.3.1
{
  description = "kdevops-ng: Linux kernel development and test automation";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    knix.url = "path:./vendor/knix";
    blktests-src = {
      url = "path:./nix/guest/none";
      flake = false;
    };
    fio-src = {
      url = "path:./nix/guest/none";
      flake = false;
    };
    pynfs-src = {
      url = "path:./nix/guest/none";
      flake = false;
    };
    xfstests-src = {
      url = "path:./nix/guest/none";
      flake = false;
    };
    # What tasks/knix/closure writes of a developer (nix/guest/home.nix).
    host = {
      url = "path:./nix/guest/none";
      flake = false;
    };
    kresults = {
      url = "github:linux-kdevops/kresults";
      inputs.nixpkgs.follows = "nixpkgs";
    };
  };

  outputs =
    {
      self,
      nixpkgs,
      knix,
      kresults,
      blktests-src,
      fio-src,
      pynfs-src,
      xfstests-src,
      host,
      ...
    }:
    let
      # A path input inside the checkout has the checkout's revision, so
      # the file none, and no revision, tells no tree from a tree.
      built =
        name: src: final: prev:
        nixpkgs.lib.optionalAttrs (!builtins.pathExists "${src}/none") {
          ${name} = prev.${name}.overrideAttrs (old: rec {
            inherit src;
            patches = [ ];
            version = "${old.version}+git${
              builtins.replaceStrings [ "-" ] [ "." ] (src.shortRev or src.dirtyShortRev or "unknown")
            }";
            name = "${old.pname}-${version}";
          });
        };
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
      # knix's nixpkgs: the patches of its overlays are made for that
      # release.
      nixosConfigurations.guest = knix.inputs.nixpkgs.lib.nixosSystem {
        specialArgs = { inherit host knix; };
        modules = [
          knix.nixosModules.backends.imageless
          {
            nixpkgs.overlays = [
              knix.overlays.default
              (built "blktests" blktests-src)
              (built "fio" fio-src)
              (built "pynfs" pynfs-src)
              (built "xfstests" xfstests-src)
            ];
          }
          ./nix/guest/guest.nix
          ./nix/guest/home.nix
        ];
      };

      packages = forAllSystems (pkgs: {
        dagu = pkgs.callPackage ./nix/dagu/package.nix { };
      });

      devShells = forAllSystems (pkgs: {
        # What another distribution's developer builds from a tree, the shell
        # has built.
        default = pkgs.mkShell {
          packages = [
            # First on PATH: checkpatch.pl --codespell finds the dictionary
            # by importing codespell, and spdxcheck.py imports the others.
            (pkgs.python3.withPackages (ps: [
              (ps.toPythonModule pkgs.codespell)
              ps.ply
              ps.gitpython
            ]))
            kresults.packages.${pkgs.stdenv.hostPlatform.system}.krecord
            # tasks/common/task lists the environment with compgen, which
            # the bash of nixpkgs' build environment is built without.
            pkgs.bashInteractive
            # The tasks take mv --exchange, journalctl --invocation and
            # systemd-ssh-proxy, which an older host's coreutils and
            # systemd lack.
            pkgs.coreutils
            pkgs.systemd
            # systemd keeps it outside bin, and ssh's ProxyCommand runs it
            # by name.
            (pkgs.runCommand "systemd-ssh-proxy" { } ''
              mkdir --parents $out/bin
              ln --symbolic ${pkgs.systemd}/lib/systemd/systemd-ssh-proxy $out/bin
            '')
          ]
          ++ checkers pkgs
          ++ [
            # What runs the workflows (docs/engines/dagu.rst).
            self.packages.${pkgs.stdenv.hostPlatform.system}.dagu
            # What keeps vendor/ in step with upstream
            # (docs/contributing/vendor.rst).
            pkgs.git-subrepo
            pkgs.gnumake
            pkgs.bc
            pkgs.b4
            pkgs.gnupg
            # nixpkgs has neither Ubuntu's keyring nor distribution-gpg-keys:
            # the host provides those two.
            pkgs.curl
            pkgs.guestfs-tools
            pkgs.dracut
            # What tasks/fio/record reads fio's JSON with.
            pkgs.jq
            pkgs.nvme-cli
            knix.packages.${pkgs.stdenv.hostPlatform.system}.lorefetch
            # fio with io_uring, which nixpkgs builds without.
            (pkgs.extend knix.overlays.fio).fio
            # qemu-img comes with it.
            pkgs.qemu
            pkgs.virtiofsd
            pkgs.socat
            pkgs.sparse
            pkgs.smatch
            pkgs.which
          ]
          # nixos-unstable marks coccinelle broken, so it comes from the
          # release that knix follows, with the OCaml it was built with.
          ++ (with knix.inputs.nixpkgs.legacyPackages.${pkgs.stdenv.hostPlatform.system}; [
            coccinelle
            ocaml-ng.ocamlPackages_4_14.ocaml
            ocaml-ng.ocamlPackages_4_14.findlib
          ])
          ++ [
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
            pkgs.clang-tools
            pkgs.libabigail
          ];
          # kbuild's host programs link against these.
          buildInputs = [
            pkgs.elfutils
            pkgs.openssl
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
