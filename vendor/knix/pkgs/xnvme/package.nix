# SPDX-License-Identifier: copyleft-next-0.3.1
#
# xNVMe: cross-platform NVMe user space library and tools.
#
# Built with libaio and liburing backends. SPDK, libvfn, ISA-L, the GPU
# paths (CUDA, HIP) and the HOMI systemd unit are disabled (not needed for
# kernel development).
#
# Source: https://github.com/xnvme/xnvme
{
  lib,
  stdenv,
  fetchurl,
  meson,
  ninja,
  pkg-config,
  libaio,
  liburing,
}:

stdenv.mkDerivation (finalAttrs: {
  pname = "xnvme";
  version = "0.8.1";

  src = fetchurl {
    url = "https://github.com/xnvme/xnvme/releases/download/v${finalAttrs.version}/xnvme-${finalAttrs.version}.tar.gz";
    hash = "sha256-/AbOIhS91hQ7RhG1kjqXgLxP55m1Lko8HIz1lL/03O4=";
  };

  nativeBuildInputs = [
    meson
    ninja
    pkg-config
  ];

  buildInputs = [
    libaio
    liburing
  ];

  mesonFlags = [
    "-Dwith-spdk=disabled"
    "-Dwith-libvfn=disabled"
    "-Dwith-isal=disabled"
    "-Dwith-cuda=disabled"
    "-Dwith-hip=disabled"
    "-Dsystemd=disabled"
    "-Dexamples=false"
    "-Dtests=false"
    "-Dbuild_subprojects=false"
  ];

  meta = {
    description = "Cross-platform NVMe user space library and tools";
    homepage = "https://xnvme.io";
    license = lib.licenses.bsd3;
    mainProgram = "xnvme";
    platforms = lib.platforms.linux;
    maintainers = [ ];
  };
})
