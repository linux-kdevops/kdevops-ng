# SPDX-License-Identifier: copyleft-next-0.3.1
#
# vllm-units: the systemd units that run vLLM as a server, for the system's
# manager and for a user's. vLLM ships none.
#
#   vllm@<config>.service        vllm serve, configured from <config>
#   vllm-ready@<config>.service  returns once that server answers /health
#
# A unit that needs the server requires vllm-ready@<config>.service and
# orders itself after it: systemd then starts the server and holds the
# unit until the server answers. Each unit file's header says where its
# configuration is read from.
#
# The units name vllm and curl by their paths in the store, so the server
# a unit runs is the one this package was built with. A NixOS system takes
# them with systemd.packages; on another distribution a user links them
# from lib/systemd/user with `systemctl --user link`.
#
# Source: https://github.com/vllm-project/vllm
{
  lib,
  stdenvNoCC,
  curl,
  vllm-lmcache,
}:

stdenvNoCC.mkDerivation {
  name = "vllm-units";

  # A store path takes no @, so the units come as their directory.
  src = lib.fileset.toSource {
    root = ./.;
    fileset = lib.fileset.fileFilter (file: file.hasExt "service") ./.;
  };

  installPhase = ''
    runHook preInstall
    for manager in system user; do
      install -D --mode=0644 --target-directory=$out/lib/systemd/$manager *.service
    done
    substituteInPlace $out/lib/systemd/*/vllm@.service \
      --replace-fail "ExecStart=vllm " "ExecStart=${vllm-lmcache}/bin/vllm "
    substituteInPlace $out/lib/systemd/*/vllm-ready@.service \
      --replace-fail "ExecStart=curl " "ExecStart=${lib.getExe curl} "
    runHook postInstall
  '';

  meta = {
    description = "systemd units that run vLLM as a server";
    license = {
      spdxId = "copyleft-next-0.3.1";
      fullName = "copyleft-next 0.3.1";
      url = "https://github.com/copyleft-next/copyleft-next/blob/master/Releases/copyleft-next-0.3.1";
      free = true;
    };
    platforms = lib.platforms.linux;
    maintainers = [ ];
  };
}
