# SPDX-License-Identifier: copyleft-next-0.3.1
# What the guest of the kvcache suite has over nix/guest/guest.nix.
{ knix, ... }:
{
  imports = [ knix.nixosModules.testSuites.kvcache ];
  environment.etc."vllm".source = ../../tasks/vllm/files/configs;
  systemd.units."nvidia-smi-dmon@.service".text = builtins.readFile (
    ../../tasks/kvcache/files + "/nvidia-smi-dmon@.service"
  );
}
