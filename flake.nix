# SPDX-License-Identifier: copyleft-next-0.3.1
{
  description = "kdevops-ng: Linux kernel development and test automation";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";
    nixpkgs-knix.url = "github:NixOS/nixpkgs/nixos-26.11";
    knix = {
      url = "path:./vendor/knix";
      inputs.nixpkgs.follows = "nixpkgs-knix";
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
      ...
    }:
    let
      systems = [
        "x86_64-linux"
        "aarch64-linux"
      ];
      forAllSystems = f: nixpkgs.lib.genAttrs systems (system: f nixpkgs.legacyPackages.${system});
      checkers = pkgs: import ./checks.nix { inherit pkgs self; };
    in
    {
      packages = forAllSystems (pkgs: {
        dagu = pkgs.callPackage ./nix/dagu/package.nix { };
        monitors = pkgs.callPackage ./nix/monitors/package.nix { };
      });

      devShells = forAllSystems (
        pkgs:
        let
          # QEMU's and the kernel's toolchains.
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
              pkgs.bashInteractive
              pkgs.coreutils
              pkgs.systemd
              # ProxyCommand runs it by name but it is not in bin
              (pkgs.runCommand "systemd-ssh-proxy" { } ''
                mkdir --parents $out/bin
                ln --symbolic ${pkgs.systemd}/lib/systemd/systemd-ssh-proxy $out/bin
              '')
            ]
            ++ (checkers pkgs).packages
            ++ [
              pkgs.nix
              pkgs.less
              pkgs.util-linux
              self.packages.${pkgs.stdenv.hostPlatform.system}.dagu
              self.packages.${pkgs.stdenv.hostPlatform.system}.monitors
              pkgs.git-subrepo # Syncs vendor/
              pkgs.curl
              pkgs.dracut
              pkgs.jq
              pkgs.nvme-cli
              knix.packages.${pkgs.stdenv.hostPlatform.system}.lorefetch
              knix.packages.${pkgs.stdenv.hostPlatform.system}.kvcache-bench
              (pkgs.extend knix.overlays.fio).fio
              pkgs.qemu
              pkgs.virtiofsd
              pkgs.socat
              pkgs.openssh_gssapi
              pkgs.cargo
              pkgs.clang-tools
            ]
            # nixpkgs has libguestfs' appliance for x86 alone.
            ++ pkgs.lib.optional (pkgs.lib.meta.availableOn pkgs.stdenv.hostPlatform pkgs.libguestfs-appliance) pkgs.guestfs-tools;
            # The kernel sets the flags it is built with itself.
            hardeningDisable = [ "all" ];
          };
        }
      );

      checks = forAllSystems (pkgs: (checkers pkgs).checks);

      formatter = forAllSystems (pkgs: pkgs.nixfmt);
    };
}
