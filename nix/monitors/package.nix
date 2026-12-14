# SPDX-License-Identifier: copyleft-next-0.3.1
{
  lib,
  python3,
  stdenv,
}:
stdenv.mkDerivation {
  pname = "kdevops-ng-monitors";
  version = "0";

  src = lib.fileset.toSource {
    root = ../..;
    fileset = lib.fileset.unions [
      ../../monitors
      ../../units/monitors
    ];
  };

  buildInputs = [ python3 ];

  makeFlags = [
    "--directory=monitors"
    "prefix=$(out)"
  ];

  postInstall = ''
    install -D --mode=0644 --target-directory="$out/lib/systemd/user" \
      "$out"/share/systemd/user/*@.service
  '';
}
