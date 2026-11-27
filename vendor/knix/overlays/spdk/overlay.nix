# SPDX-License-Identifier: copyleft-next-0.3.1
#
# Install the SPDK NVMe example exercisers nixpkgs builds but doesn't ship:
# cmb_copy (Controller Memory Buffer) and pmr_persistence (Persistent Memory
# Region), for testing emulated NVMe CMB/PMR from SPDK's userspace driver.
final: prev: {
  spdk = prev.spdk.overrideAttrs (prevAttrs: rec {
    version = "26.09";
    src = prev.fetchFromGitHub {
      owner = "spdk";
      repo = "spdk";
      tag = "v${version}";
      hash = "sha256-aQt+zur1r/x7m+RMcI2GoqIMZR7/ZCwmFRgTabjaveM=";
      fetchSubmodules = true;
    };
    # 26.09 passes uv a USE_SYSTEM_PYTHON flag, which the install line
    # nixpkgs' postPatch rewrites for 26.01 does not have.
    postPatch = ''
      patchShebangs .
      substituteInPlace python/Makefile \
        --replace-fail "uv pip install \$(USE_SYSTEM_PYTHON) --prefix=" \
                       "python3 -m pip install --no-deps --no-build-isolation --prefix="
    '';
    # nixpkgs exports AS=nasm for 26.01's ISA-L. 26.09's ISA-L then tests
    # `vpcompressb zmm0, k1, zmm1`, which nasm 3 rejects, while unset it
    # probes nasm itself with the {k1} form.
    preConfigure = "unset AS";
    # 26.09 generates its RPC header and docs with scripts/genrpc.py.
    nativeBuildInputs = prevAttrs.nativeBuildInputs ++ (with prev.python3.pkgs; [
      jinja2
      pyyaml
      tabulate
    ]);
    # Prepend so the package's own postInstall rpath cleanup covers these too.
    postInstall = ''
      for ex in cmb_copy pmr_persistence; do
        test -x build/examples/$ex
        install --mode=755 build/examples/$ex $out/bin/spdk_nvme_$ex
      done
    ''
    + (prevAttrs.postInstall or "");
  });
}
