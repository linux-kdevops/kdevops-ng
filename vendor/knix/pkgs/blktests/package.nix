# SPDX-License-Identifier: copyleft-next-0.3.1
#
# blktests: test framework for the Linux kernel block layer and
# storage stack. Installs the check runner with its tests, shared
# helpers, and the compiled src/ helper programs under
# $out/blktests; check runs from that directory (its tests/ and
# common/ paths are relative) and writes only where --output and
# --config point.
#
# liburing gates the io_uring helpers and recent kernel headers gate
# miniublk; both are feature-detected by src/Makefile.
#
# The source is linux-kdevops' fork, upstream's head with the changes
# queued for it: each test runs in a transient systemd scope with a
# time limit, a hung test's blocked tasks are logged, and the sg
# helpers install under src/sg, where the tests resolve them.
#
# Source: https://github.com/linux-kdevops/blktests
# Upstream: https://github.com/linux-blktests/blktests
{
  lib,
  stdenv,
  fetchFromGitHub,
  liburing,
}:

stdenv.mkDerivation {
  pname = "blktests";
  version = "0-unstable-2026-11-27";

  src = fetchFromGitHub {
    owner = "linux-kdevops";
    repo = "blktests";
    rev = "fdd0d0c263a4dfdade77da0231180d46b5cf376a";
    hash = "sha256-jFogG7Ypp81gybEWsoIsTBMnc3SO9RFX8zQqSNTmT3M=";
  };

  buildInputs = [ liburing ];

  makeFlags = [ "prefix=${placeholder "out"}" ];

  enableParallelBuilding = true;

  meta = {
    description = "Linux kernel block layer test suite";
    homepage = "https://github.com/linux-blktests/blktests";
    license = lib.licenses.gpl3Plus;
    platforms = lib.platforms.linux;
    maintainers = [ ];
  };
}
