# SPDX-License-Identifier: copyleft-next-0.3.1
#
# Dagu's command without the pages its server serves, as tasks/dagu/build
# builds it.
{
  lib,
  buildGo127Module,
  fetchFromGitHub,
}:
buildGo127Module (finalAttrs: {
  pname = "dagu";
  version = "2.28.1-unstable-2026-12-08";
  # The branch kdevops-ng/main: what Dagu's upstream has not merged
  # (docs/engines/dagu.rst).
  src = fetchFromGitHub {
    owner = "dagomez137";
    repo = "dagu";
    rev = "86298c02fe3db7043be4e0cfe55f67d0ef9bd121";
    hash = "sha256-MFEafwmFGJyPYoqq8AvWbRIeSQV+Cw+JEw2NnMRERuY=";
  };
  vendorHash = "sha256-6nMtGwFVn3MG0eKMSUNWKogxc3ovjNlbhoo2QYmxuMY=";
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
