# SPDX-License-Identifier: copyleft-next-0.3.1
#
# Let xfsprogs build from a developer's own source (an `xfsprogs-src` override),
# not only the release tarball.
#
# xfsprogs keeps its custom install-sh -- the one that understands the
# `-T so_dot_version` keyword the shared-library install uses -- at
# include/install-sh, while configure.ac's AC_CONFIG_AUX_DIR([.]) makes autoreconf
# drop a *standard* install-sh at the repo root. A release tarball ships the custom
# root install-sh, so autoreconf (run without --force) leaves it alone; a git
# checkout has none, so autoreconf's standard install-sh wins and `make install`
# dies with "so_dot_version does not exist". Restore the custom install-sh after
# configure and patch its shebang. Harmless for the tarball (same file), decisive
# for a git src.
#
# The release follows the kernel's: xfsprogs 6.19 has no `xfs_io healthmon`,
# which the XFS health monitor tests in xfstests need, so take 7.2.0 or later.
#
# configure builds `xfs_io log_writes`, which marks a dm-log-writes device,
# only when it finds libdevmapper; xfstests' generic/470 skips without it.
final: prev: {
  xfsprogs = prev.xfsprogs.overrideAttrs (prevAttrs: rec {
    version = "7.3.0";
    src = prev.fetchurl {
      url = "mirror://kernel/linux/utils/fs/xfs/xfsprogs/xfsprogs-${version}.tar.xz";
      hash = "sha256-MQwR6eHTNgZJIcwSPeXISjMdWr48O4KurbiaGR00tEk=";
    };
    buildInputs = (prevAttrs.buildInputs or [ ]) ++ [ prev.lvm2 ];
    postConfigure = (prevAttrs.postConfigure or "") + ''
      cp -f include/install-sh install-sh
      patchShebangs install-sh include/install-sh
    '';
  });
}
