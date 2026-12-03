# SPDX-License-Identifier: copyleft-next-0.3.1
# What the guest of the kvcache suite has over nix/guest/guest.nix: vLLM
# with LMCache and kvcache-bench, and the configurations of
# tasks/vllm/files/configs where the units of vLLM read them.
{ knix, ... }:
{
  imports = [ knix.nixosModules.testSuites.kvcache ];
  environment.etc."vllm".source = ../../tasks/vllm/files/configs;
}
