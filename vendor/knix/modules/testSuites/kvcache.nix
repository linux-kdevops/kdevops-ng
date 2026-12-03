# SPDX-License-Identifier: copyleft-next-0.3.1
#
# kvcache: KV cache characterisation of an LLM server. vLLM serves a
# model with LMCache as its KV connector, and kvcache-bench replays
# recorded multi-turn agent sessions against it.
#
# The server runs as the units of pkgs/vllm-units, one instance for each
# configuration in /etc/vllm, which the system that imports this module
# gives with environment.etc. This module declares no unit for a replay:
# whoever starts kvcache-bench requires vllm-ready@<config>.service, and
# systemd starts the server and holds the replay until the server answers.
#
# vLLM, torch and LMCache come from pkgsUnstable, the one Python
# environment vLLM imports the LMCache connector from. vLLM runs on the
# CPU, where LMCache has no connector and falls back to recomputing. The
# gpu profile would make them the CUDA builds, but nixpkgs marks vLLM's
# CUDA build broken, so the two are refused together.
#
# Source: https://github.com/vllm-project/vllm
# Source: https://github.com/LMCache/LMCache
{ config, pkgs, ... }:
{
  assertions = [
    {
      assertion = !(config.nixpkgs.config.cudaSupport or false);
      message = "testSuites.kvcache: nixpkgs marks vLLM's CUDA build broken, so it cannot be composed with profiles.gpu yet.";
    }
  ];

  systemd.packages = [ pkgs.vllm-units ];

  environment.systemPackages = [
    pkgs.vllm-lmcache
    pkgs.kvcache-bench
  ];
}
