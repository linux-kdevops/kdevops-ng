# SPDX-License-Identifier: copyleft-next-0.3.1
{
  description = "kdevops-ng: Linux kernel development and test automation";

  inputs = {
    # The pins and when each moves: designs/nix.md.
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";
    nixpkgs-knix.url = "github:NixOS/nixpkgs/nixos-26.11";
    knix = {
      url = "path:./vendor/knix";
      inputs.nixpkgs.follows = "nixpkgs-knix";
    };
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
    # What tasks/knix/host writes of a developer (nix/guest/home.nix).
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
      # What the checks run (docs/contributing/index.rst).
      checkers = pkgs: [
        pkgs.git
        pkgs.python3
        pkgs.shellcheck
        pkgs.shfmt
        pkgs.black
        pkgs.ruff
        pkgs.pyright
        pkgs.nixfmt
        pkgs.pre-commit
        pkgs.stdenv.cc
        pkgs.clang-tools
        pkgs.checkmake
        pkgs.gawk
        pkgs.systemdMinimal
        pkgs.python3Packages.doc8
        pkgs.markdownlint-cli2
        pkgs.yamllint
        (docsPython pkgs)
      ];
    in
    {
      # knix's nixpkgs: the patches of its overlays are made for that
      # release.
      nixosConfigurations =
        let
          system =
            modules:
            knix.inputs.nixpkgs.lib.nixosSystem {
              specialArgs = { inherit host knix; };
              inherit modules;
            };
          guest = [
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
        in
        {
          guest = system guest;
          # A system of its own: vLLM's closure is 6 GiB that no other
          # suite uses, and a module in guest.nix would change the shape
          # of every machine.
          kvcache = system (guest ++ [ ./nix/guest/kvcache.nix ]);
          minimal = nixpkgs.lib.nixosSystem {
            modules = [ ./nix/guest/minimal.nix ];
          };
        };

      packages = forAllSystems (pkgs: {
        dagu = pkgs.callPackage ./nix/dagu/package.nix { };
        monitors = pkgs.callPackage ./nix/monitors/package.nix { };
      });

      devShells = forAllSystems (
        pkgs:
        let
          # QEMU's and the kernel's toolchains, and the kernel's checkers,
          # whose wrappers find what they need. QEMU's gcc and pkg-config
          # come first: they find the kernel's libraries too.
          inherit (knix.devShells.${pkgs.stdenv.hostPlatform.system}) build-qemu check-kernel;
        in
        {
          # What another distribution's developer builds from a tree, the shell
          # has built.
          default = pkgs.mkShell {
            inputsFrom = [
              build-qemu
              check-kernel
            ];
            packages = [
              # First on PATH: checkpatch.pl --codespell finds the dictionary
              # by importing codespell, and spdxcheck.py imports ply and
              # gitpython. QEMU's configure builds its venv with the rest.
              (pkgs.python3.withPackages (ps: [
                (ps.toPythonModule pkgs.codespell)
                ps.ply
                ps.gitpython
                ps.setuptools
                ps.wheel
                ps.pip
                ps.distlib
                ps.sphinx
                ps.sphinx-rtd-theme
              ]))
              kresults.packages.${pkgs.stdenv.hostPlatform.system}.krecord
              # tasks/lorefetch/fetch matches paths with compgen, which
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
              # What tasks/knix/closure runs: the shell has no PATH of the host.
              pkgs.nix
              # git's pager, which the host's PATH gave the shell before.
              pkgs.less
              # taskset, with which tasks/qemu-system/processors counts the
              # processors of a list.
              pkgs.util-linux
              # What runs the workflows (docs/engines/dagu.rst).
              self.packages.${pkgs.stdenv.hostPlatform.system}.dagu
              self.packages.${pkgs.stdenv.hostPlatform.system}.monitors
              # What keeps vendor/ in step with upstream
              # (docs/contributing/vendor.rst).
              pkgs.git-subrepo
              # nixpkgs has neither Ubuntu's keyring nor distribution-gpg-keys:
              # the host provides those two.
              pkgs.curl
              pkgs.dracut
              # What tasks/fio/record reads fio's JSON with.
              pkgs.jq
              pkgs.nvme-cli
              pkgs.dmidecode
              pkgs.perf
              pkgs.pciutils
              knix.packages.${pkgs.stdenv.hostPlatform.system}.lorefetch
              knix.packages.${pkgs.stdenv.hostPlatform.system}.kvcache-bench
              # fio with io_uring, which nixpkgs builds without.
              (pkgs.extend knix.overlays.fio).fio
              # qemu-img comes with it.
              pkgs.qemu
              pkgs.virtiofsd
              pkgs.socat
              pkgs.openssh_gssapi
              pkgs.cargo
              # What tasks/kernel/clang-tidy runs.
              pkgs.clang-tools
            ]
            # nixpkgs has libguestfs' appliance for x86 alone.
            ++ pkgs.lib.optional (pkgs.lib.meta.availableOn pkgs.stdenv.hostPlatform pkgs.libguestfs-appliance) pkgs.guestfs-tools;
            # The kernel sets the flags it is built with itself.
            hardeningDisable = [ "all" ];
          };
        }
      );

      checks = forAllSystems (pkgs: {
        lint =
          pkgs.runCommand "kdevops-ng-lint"
            {
              nativeBuildInputs = checkers pkgs ++ [
                self.packages.${pkgs.stdenv.hostPlatform.system}.dagu
              ];
            }
            ''
              cd ${./.}
              shellcheck --external-sources --source-path=SCRIPTDIR \
                scripts/check-style.sh scripts/commit-msg \
                scripts/docs scripts/serve scripts/check-profiles.sh \
                $(find tasks engines -type f ! -path '*/files/*' ! -name '*.yaml')
              shfmt --diff scripts/check-style.sh scripts/commit-msg \
                scripts/docs scripts/serve \
                scripts/check-profiles.sh tasks engines
              black --check monitors monitors/kmon scripts tests docs/conf.py
              ruff check --no-cache monitors monitors/kmon scripts tests
              HOME=$TMPDIR pyright
              HOME=$TMPDIR pyright monitors/kmon
              nixfmt --check flake.nix $(find nix -name '*.nix')
              for cf in monitors/*.c; do
                cc -fsyntax-only -Wall -Wextra "$cf"
                clang-format --dry-run --Werror "$cf"
                clang-tidy --quiet --extra-arg=-Wall --extra-arg=-Wextra "$cf"
              done
              checkmake --config=.checkmake monitors/Makefile
              python3 scripts/check-syntax.py \
                $(find tasks -name '*.awk') \
                pyrightconfig.json .markdownlint-cli2.jsonc \
                .agents/hooks.json ruff.toml
              udevadm verify $(find tasks -name '*.rules')
              doc8 docs
              markdownlint-cli2 '**/*.md'
              yamllint --strict .pre-commit-config.yaml .readthedocs.yaml \
                $(find engines tasks -name '*.yaml' -o -name '*.yml')
              HOME=$TMPDIR dagu --config engines/dagu/config.yaml validate \
                $(find engines/dagu/dags -name '*.yaml')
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
                # getopt, for the tasks that the tests run.
                pkgs.util-linux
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
