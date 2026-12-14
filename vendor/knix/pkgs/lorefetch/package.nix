# SPDX-License-Identifier: copyleft-next-0.3.1
#
# lorefetch, which fetches the threads a search of lore.kernel.org
# matches into an mbox or a maildir, in place of lei. It solves the
# archive's Anubis challenge and downloads the gzipped mbox of the
# results, as the web interface does.
#
# This is dagomez137's fork at the head of its dagomez/main branch: it
# adds the incremental maildir fetch (only mail the maildir lacks is
# written), sent to jwdevantier/lorefetch as its pull request 1. The
# module has no dependencies, so there is nothing to vendor.
#
# Source: https://github.com/dagomez137/lorefetch
{
  lib,
  buildGoModule,
  fetchFromGitHub,
}:

buildGoModule {
  pname = "lorefetch";
  version = "0-unstable-2026-01-26";

  src = fetchFromGitHub {
    owner = "dagomez137";
    repo = "lorefetch";
    rev = "25addf792c95779f0955d93654c6e722d6c59edd";
    hash = "sha256-FrPX5gVwt2JyytMdnZrtY6OtnsRIOjdQkbfdyyvLRVM=";
  };

  patches = lib.filesystem.listFilesRecursive ./patches;

  vendorHash = null;

  ldflags = [
    "-s"
    "-w"
    "-X main.version=0.2026.01.26"
  ];

  doInstallCheck = true;
  installCheckPhase = ''
    $out/bin/lorefetch --version
  '';

  meta = {
    description = "Fetch lore.kernel.org search results as an mbox or maildir";
    homepage = "https://github.com/dagomez137/lorefetch";
    license = lib.licenses.gpl3Plus;
    mainProgram = "lorefetch";
  };
}
