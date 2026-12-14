# A driver compiles the PTX of no nvcc newer than its own release, so the
# whole set is built with the CUDA release that config.cudaVersion names,
# and with nixpkgs' default where it names none.
final: prev:
let
  inherit (prev) lib;
  version = prev.config.cudaVersion or null;
  multiGpu = [
    "cuda-core"
    "nccl4py"
  ];
in
lib.optionalAttrs (version != null) {
  cudaPackages = final."cudaPackages_${builtins.replaceStrings [ "." ] [ "_" ] version}";
}
// lib.optionalAttrs (version != null && lib.versionOlder version "13.5") {
  # cuda-core 1.3.0 builds with no cuda-bindings older than 13.5.0, and
  # FlashInfer imports it and nccl4py only to talk between GPUs.
  pythonPackagesExtensions = prev.pythonPackagesExtensions ++ [
    (_: pythonPrev: {
      flashinfer-python = pythonPrev.flashinfer-python.overridePythonAttrs (old: {
        dependencies = builtins.filter (
          dependency: !builtins.elem (dependency.pname or "") multiGpu
        ) old.dependencies;
        pythonRemoveDeps = old.pythonRemoveDeps ++ [ "nccl4py" ];
      });
    })
  ];
}
