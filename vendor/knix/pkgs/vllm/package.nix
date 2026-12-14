# SPDX-License-Identifier: copyleft-next-0.3.1
#
# vllm: nixpkgs' vLLM, with LMCache in its Python environment and the
# systemd units that run it as a server, of which vLLM ships none.
#
# Source: https://github.com/vllm-project/vllm
{
  lib,
  coreutils,
  curl,
  lmcache,
  makeWrapper,
  pkgsUnstable,
  stdenvNoCC,
}:

let
  inherit (pkgsUnstable.python313Packages)
    flashinfer-python
    quack-kernels
    requiredPythonModules
    torch
    vllm
    ;
  inherit (torch) cudaSupport;

  # flash-attention pins CUTLASS 3.8.0 as a submodule. Its Hopper kernels
  # do not compile with vLLM's 4.7.1, which nixpkgs links in its place.
  cutlass = pkgsUnstable.fetchFromGitHub {
    name = "cutlass-source";
    owner = "NVIDIA";
    repo = "cutlass";
    rev = "62750a2b75c802660e4894434dc55e839f322277";
    hash = "sha256-eL64JYiFAqrn6OJDzijpMR4DbEB4El/8yT7++iCZBlE=";
  };

  vllm-flash-attn = vllm.vllm-flash-attn.overrideAttrs {
    # nixpkgs' one patch adapts the Hopper kernels to the newer CUTLASS.
    patches = [ ];
    buildPhase = ''
      rm -rf csrc/cutlass
      ln -sf ${cutlass} csrc/cutlass
    '';
  };

  server = (vllm.override { inherit vllm-flash-attn; }).overrideAttrs (old: {
    # vLLM imports the LMCache connector by name, and QuACK as a model
    # warms up on a GPU, though nixpkgs takes it for flash-attention's alone.
    propagatedBuildInputs =
      old.propagatedBuildInputs ++ [ lmcache ] ++ lib.optionals cudaSupport [ quack-kernels ];

    # nixpkgs has neither, and vLLM imports each only where it is used: to
    # decode video on the GPU, and to mark scopes for a profiler.
    pythonRemoveDeps = old.pythonRemoveDeps ++ [
      "nvtx"
      "PyNvVideoCodec"
    ];

    # DeepGEMM includes the headers of libdw, and opens it only as it runs.
    buildInputs = old.buildInputs ++ lib.optionals cudaSupport [ pkgsUnstable.elfutils ];

    # vLLM builds DeepGEMM inside DeepGEMM's own tree, which nixpkgs gives
    # from the store, where nothing is written. The environment's
    # DEEPGEMM_SRC_DIR is read before the flag of CMake.
    preBuild =
      (old.preBuild or "")
      + lib.optionalString cudaSupport ''
        for flag in ''${cmakeFlags[*]}; do
          case $flag in
          -DDEEPGEMM_SRC_DIR*)
            cp --recursive --no-preserve=mode "''${flag#*=}" "$TMPDIR/deepgemm"
            export DEEPGEMM_SRC_DIR=$TMPDIR/deepgemm
            ;;
          esac
        done
      '';

    # nixpkgs marks the CUDA build broken, and refuses aarch64 for the CPU
    # extension, which the CUDA build leaves out.
    meta =
      old.meta
      // {
        broken = false;
      }
      // lib.optionalAttrs cudaSupport {
        badPlatforms = lib.remove "aarch64-linux" old.meta.badPlatforms;
      };
  });

  # The out of each module: torch is in the requirements by its dev.
  modules = lib.makeSearchPath pkgsUnstable.python313.sitePackages (
    map (module: module.out) (requiredPythonModules ([ server ] ++ server.propagatedBuildInputs))
  );
in
# The units and the wrapper are apart from the build of vLLM, which takes
# an hour, so that a change to either costs none of it.
stdenvNoCC.mkDerivation {
  pname = "vllm";
  inherit (server) version meta;

  dontUnpack = true;
  nativeBuildInputs = [ makeWrapper ];

  # FlashInfer compiles its kernels as a model first uses them, with the
  # nvcc and the headers of CUDA_HOME. LMCache's connector starts its
  # server with the bare interpreter, which finds a module by PYTHONPATH.
  # The driver opens its PTX compiler by name, which this process finds
  # only by LD_LIBRARY_PATH on a host whose loader cache it does not read.
  installPhase = ''
    runHook preInstall
    makeWrapper ${server}/bin/vllm $out/bin/vllm \
      --prefix PYTHONPATH : ${modules} \
      ${lib.optionalString cudaSupport "--set-default CUDA_HOME ${flashinfer-python.cudaHome} --suffix LD_LIBRARY_PATH : /run/opengl-driver/lib"}
    for manager in system user; do
      install -D --mode=0644 --target-directory=$out/lib/systemd/$manager ${./units}/*.service
    done
    substituteInPlace $out/lib/systemd/*/vllm@.service \
      --replace-fail "ExecStart=vllm " "ExecStart=$out/bin/vllm " \
      --replace-fail "ExecStartPre=rm " "ExecStartPre=${lib.getExe' coreutils "rm"} "
    substituteInPlace $out/lib/systemd/*/vllm-ready@.service \
      --replace-fail "ExecStart=curl " "ExecStart=${lib.getExe curl} "
    runHook postInstall
  '';

  passthru = { inherit server; };
}
