# SPDX-License-Identifier: copyleft-next-0.3.1
# A NixOS system of nixpkgs alone, which boots its own kernel and initrd
# with the host's store as its one share.
{ modulesPath, ... }:
{
  imports = [
    # The virtio and virtiofs drivers of the initrd.
    (modulesPath + "/profiles/qemu-guest.nix")
    (modulesPath + "/profiles/minimal.nix")
  ];
  nixpkgs.hostPlatform = "x86_64-linux";
  system.stateVersion = "26.11";
  boot.loader.grub.enable = false;
  fileSystems."/" = {
    device = "none";
    fsType = "tmpfs";
    options = [ "mode=0755" ];
  };
  fileSystems."/nix/store" = {
    device = "store";
    fsType = "virtiofs";
  };
  networking.useNetworkd = true;
  # The store is the host's, read-only.
  nix.enable = false;
  # Root's key is the machine's credential ssh.authorized_keys.root.
  services.openssh.enable = true;
}
