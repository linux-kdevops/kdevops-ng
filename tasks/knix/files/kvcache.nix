# SPDX-License-Identifier: copyleft-next-0.3.1
# What the guest of the kvcache suite has over guest.nix.
{ knix, ... }:
{
  imports = [ knix.nixosModules.testSuites.kvcache ];
  environment.etc."vllm".source = ../../vllm/files/configs;
  systemd.units."nvidia-smi-dmon@.service".text = builtins.readFile (
    ../../kvcache/files + "/nvidia-smi-dmon@.service"
  );
}
