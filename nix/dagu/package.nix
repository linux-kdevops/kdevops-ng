# SPDX-License-Identifier: copyleft-next-0.3.1
#
# Dagu's command without the pages its server serves, as tasks/dagu/build
# builds it.
{
  lib,
  buildGo127Module,
  fetchFromGitHub,
  fetchurl,
  go_1_27,
}:
let
  # Dagu's go.mod asks for Go 1.27.4, and nixos-unstable has 1.27.3.
  go = go_1_27.overrideAttrs (
    finalAttrs: _: {
      version = "1.27.4";
      src = fetchurl {
        url = "https://go.dev/dl/go${finalAttrs.version}.src.tar.gz";
        hash = "sha256-c8+4VxrsDAEXdofbhxY9Rqog6XeWcncokaoXZU2aYJk=";
      };
    }
  );
in
(buildGo127Module.override { inherit go; }) (finalAttrs: {
  pname = "dagu";
  version = "2.27.0-unstable-2026-11-26";
  # The branch kdevops-ng/main: what Dagu's upstream has not merged
  # (docs/engines/dagu.rst).
  src = fetchFromGitHub {
    owner = "dagomez137";
    repo = "dagu";
    rev = "3744544c2ba5b5d92d8374f30e73a4778a569e87";
    hash = "sha256-vcNz4ID34/PAVeu5faM7aZWP+Lp6CF52oYXHTS6ck3g=";
  };
  vendorHash = "sha256-M9NviqkZghhLwwzopvmyqGZ4jfAqWrQOae0XFYUR+zY=";
  subPackages = [ "cmd" ];
  ldflags = [ "-X main.version=${finalAttrs.version}" ];
  # Upstream's tests call /bin/bash and /bin/echo, which the build sandbox
  # lacks.
  doCheck = false;
  postInstall = ''
    mv $out/bin/cmd $out/bin/dagu
  '';
  meta = {
    description = "Workflow engine that runs YAML-defined DAGs";
    homepage = "https://github.com/dagucloud/dagu";
    license = lib.licenses.gpl3Plus;
    mainProgram = "dagu";
  };
})
