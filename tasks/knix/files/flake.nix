# SPDX-License-Identifier: copyleft-next-0.3.1
{
  description = "kdevops-ng: the NixOS systems that tasks/knix/closure builds";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";
    knix = {
      url = "path:../../../vendor/knix";
      inputs.nixpkgs.follows = "nixpkgs";
    };
    blktests-src = {
      url = "path:./none";
      flake = false;
    };
    fio-src = {
      url = "path:./none";
      flake = false;
    };
    pynfs-src = {
      url = "path:./none";
      flake = false;
    };
    xfstests-src = {
      url = "path:./none";
      flake = false;
    };
    # What tasks/knix/host writes of a developer (home.nix).
    host = {
      url = "path:./none";
      flake = false;
    };
  };

  outputs =
    {
      nixpkgs,
      knix,
      blktests-src,
      fio-src,
      pynfs-src,
      xfstests-src,
      host,
      ...
    }:
    let
      # Custom Package swap mechanism. Used in closure-tree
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
    in
    {
      nixosConfigurations =
        let
          system =
            modules:
            nixpkgs.lib.nixosSystem {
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
            ./guest.nix
            ./home.nix
          ];
        in
        {
          guest = system guest;
          # kvcache is separate because vLLM's closure is too big (6GiB)
          kvcache = system (guest ++ [ ./kvcache.nix ]);
        };
    };
}
