# SPDX-License-Identifier: copyleft-next-0.3.1
#
# tgt's SSC backend serves a file as a tape. It rejects ERASE, answers a
# read at end of data so that Linux's st takes the read for a full one, and
# spaces back over filemarks to the wrong block, so xfsdump can neither
# erase the tape, nor write to a blank one, nor append a dump. Fix the
# three, as tape drives behave.
final: prev: {
  tgt = prev.tgt.overrideAttrs (prevAttrs: rec {
    version = "1.0.98";
    src = prev.fetchFromGitHub {
      owner = "fujita";
      repo = "tgt";
      rev = "v${version}";
      hash = "sha256-8ckT8H12/VdCz0j7B85sLtkRXPXzrI9PiNYN3LUfrp0=";
    };
    # 1.0.98 installs the example configurations under docdatadir, which
    # defaults to /usr/share/doc/packages.
    installFlags = (prevAttrs.installFlags or [ ]) ++ [
      "docdatadir=${placeholder "out"}/share/doc"
    ];
    patches = (prevAttrs.patches or [ ]) ++ [
      ./patches/tgt-ssc-erase-end-of-data.patch
      ./patches/tgt-ssc-space-back-filemarks.patch
    ];
  });
}
