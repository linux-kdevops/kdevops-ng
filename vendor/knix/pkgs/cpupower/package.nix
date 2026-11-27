# SPDX-License-Identifier: copyleft-next-0.3.1
#
# Standalone cpupower built from a kernel source tree.
#
# nixpkgs cpupower is tied to linuxPackages and requires a
# NixOS-built kernel. This package builds from any kernel source,
# defaulting to the latest stable release when no override is provided:
# nixpkgs' linux_latest trails it.
{
  lib,
  stdenv,
  buildPackages,
  fetchurl,
  pciutils,
  gettext,
  which,
}:

stdenv.mkDerivation rec {
  pname = "cpupower";
  version = "7.3.6";
  src = fetchurl {
    url = "mirror://kernel/linux/kernel/v${lib.versions.major version}.x/linux-${version}.tar.xz";
    hash = "sha256-gYPUdadqD6/6ktbNUAr0IfWJ39AwCg8QYLuHXhHUVyM=";
  };

  nativeBuildInputs = [
    gettext
    which
  ];
  buildInputs = [ pciutils ];

  postPatch = ''
    cd tools/power/cpupower
    substituteInPlace Makefile \
      --replace-fail /bin/true ${buildPackages.coreutils}/bin/true \
      --replace-fail /usr/bin/install ${buildPackages.coreutils}/bin/install
  '';

  makeFlags = [
    "CROSS=${stdenv.cc.targetPrefix}"
    "CC=${stdenv.cc.targetPrefix}cc"
    "LD=${stdenv.cc.targetPrefix}cc"
  ];

  installFlags = lib.mapAttrsToList (n: v: "${n}dir=${placeholder "out"}/${v}") {
    bin = "bin";
    sbin = "sbin";
    man = "share/man";
    include = "include";
    lib = "lib";
    libexec = "libexec";
    locale = "share/locale";
    doc = "share/doc/cpupower";
    conf = "etc";
    bash_completion_ = "share/bash-completion/completions";
    unit = "lib/systemd/system";
  };

  enableParallelBuilding = true;

  meta = {
    description = "Tool to examine and tune power saving features";
    homepage = "https://www.kernel.org/";
    license = lib.licenses.gpl2Only;
    mainProgram = "cpupower";
    platforms = lib.platforms.linux;
    maintainers = [ ];
  };
}
