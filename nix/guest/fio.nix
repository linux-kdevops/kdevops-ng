# SPDX-License-Identifier: copyleft-next-0.3.1
# The system of a fio machine, on knix's imageless backend.
{ lib, pkgs, ... }:
{
  nixpkgs.hostPlatform = lib.mkDefault "x86_64-linux";
  # The backend starts a login prompt on a virtio console, which the
  # machine lacks.
  systemd.services."serial-getty@hvc0".enable = lib.mkForce false;
  environment.systemPackages = [
    pkgs.fio
    pkgs.nvme-cli
  ];
}
