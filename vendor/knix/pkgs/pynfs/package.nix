# SPDX-License-Identifier: copyleft-next-0.3.1
#
# pynfs: Python NFSv4 conformance test suite covering NFSv4.0,
# NFSv4.1, and pNFS block layouts with Kerberos bindings.
#
# pynfs has no install of its own: the top-level setup.py builds the
# 4 sub-packages (xdr, rpc, nfs4.1, nfs4.0) in place, generating the
# XDR code and SWIG Kerberos bindings beside the sources. Each
# version's testserver.py imports them from the tree, by paths relative
# to the directory it runs in, which is therefore the version's
# directory. The whole built tree is the package, under $out/lib/pynfs.
#
# No formal releases exist. We pin to a commit.
#
# Source: https://github.com/linux-nfs/pynfs
{
  lib,
  stdenv,
  python3,
  fetchFromGitHub,
  swig,
  krb5,
}:

let
  python = python3.withPackages (ps: [
    ps.gssapi
    ps.ply
    ps.setuptools
    # Python 3.13 removed xdrlib, which the RPC code imports.
    (ps.buildPythonPackage rec {
      pname = "standard-xdrlib";
      version = "3.13.0";
      pyproject = true;
      src = ps.fetchPypi {
        pname = "standard_xdrlib";
        inherit version;
        hash = "sha256-ktt5qm8VZcSDpe9zyzZ6K4tKRRMOSiuV6W/ixDGbzVU=";
      };
      build-system = [ ps.setuptools ];
    })
  ]);
in
stdenv.mkDerivation {
  pname = "pynfs";
  version = "0-unstable-2026-11-20";

  src = fetchFromGitHub {
    owner = "linux-nfs";
    repo = "pynfs";
    rev = "e315fb80532a0d304d5abc8b5cd2801c00a4fe4e";
    hash = "sha256-T7MF0gOvKZ0BZPDfNfOQGeWOhPQydFC1sv0eH7sDcWc=";
  };

  nativeBuildInputs = [
    python
    swig
    krb5.dev
  ];

  buildInputs = [
    python
    krb5
  ];

  buildPhase = ''
    runHook preBuild
    python setup.py build
    runHook postBuild
  '';

  installPhase = ''
    runHook preInstall
    mkdir --parents $out/lib
    cp --recursive . $out/lib/pynfs
    patchShebangs --host $out/lib/pynfs
    runHook postInstall
  '';

  meta = {
    description = "Python NFSv4 conformance test suite";
    homepage = "https://github.com/linux-nfs/pynfs";
    license = lib.licenses.gpl2Only;
    platforms = lib.platforms.linux;
    maintainers = [ ];
  };
}
