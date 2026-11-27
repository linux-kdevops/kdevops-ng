# SPDX-License-Identifier: copyleft-next-0.3.1
# The system of a guest that runs any of the suites, on knix's imageless
# backend. Each suite's module brings the users, services and programs
# its tests ask for.
{ knix, lib, ... }:
{
  imports = [
    knix.nixosModules.testSuites.blktests
    knix.nixosModules.testSuites.fio
    knix.nixosModules.testSuites.fstests
    knix.nixosModules.testSuites.pynfs
  ];
  nixpkgs.hostPlatform = lib.mkDefault "x86_64-linux";
  # The backend starts a login prompt on a virtio console, which the
  # machine lacks.
  systemd.services."serial-getty@hvc0".enable = lib.mkForce false;
}
