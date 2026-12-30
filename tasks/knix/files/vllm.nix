# SPDX-License-Identifier: copyleft-next-0.3.1
# Evaluate knix's vllm package for this host's architecture, with CUDA
# narrowed to the capabilities and release given when either is non-empty.
{
  checkout,
  cudaCapabilities ? "",
  cudaVersion ? "",
}:
let
  knix = builtins.getFlake "git+file://${checkout}?dir=vendor/knix";
  system = builtins.currentSystem;
  words = builtins.filter builtins.isString (builtins.split "[[:space:]]+" cudaCapabilities);
  capabilities = builtins.filter (word: word != "") words;
in
if cudaCapabilities == "" && cudaVersion == "" then
  knix.packages.${system}.vllm
else
  (knix.legacyPackages.${system}.cuda.override (
    {
      cudaCapabilities = capabilities;
    }
    // (if cudaVersion == "" then { } else { inherit cudaVersion; })
  )).vllm
