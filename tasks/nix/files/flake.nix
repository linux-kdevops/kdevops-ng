# SPDX-License-Identifier: copyleft-next-0.3.1
{
  description = "kdevops-ng: the NixOS systems that tasks/nix/closure builds";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.11";

  outputs =
    { nixpkgs, ... }:
    {
      nixosConfigurations.minimal = nixpkgs.lib.nixosSystem {
        modules = [ ./minimal.nix ];
      };
    };
}
