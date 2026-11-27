# SPDX-License-Identifier: copyleft-next-0.3.1
#
# Override xfstests to a current version. The nixpkgs version
# (2023.05.14) fails to build with modern GCC due to
# -Werror=implicit-function-declaration in ltp/fsx.c.
#
# The source is linux-kdevops' fork: the for-next branch of
# xfstests-dev with the changes queued for it. Each test's scope gets a
# time limit (TEST_TIMEOUT, TEST_TIMEOUTS), RECREATE_TEST_DEV formats a
# test device that was never formatted, XUNIT_TESTCASES keeps each
# test's xunit result on storage that outlives the guest, and
# REQUIRE_ONLY=yes stops a test after its requirements.
#
# The nixpkgs recipe handles the packaging quirks (path patching,
# wrapper script, libtool workaround). Beside the version and source,
# the override adds libraries and install fixes, each explained where
# it is set.
#
# Source: https://github.com/linux-kdevops/fstests
# Upstream: https://git.kernel.org/pub/scm/fs/xfs/xfstests-dev.git
final: prev: {
  xfstests = prev.xfstests.overrideAttrs (prevAttrs: {
    version = "2026.10.15-unstable-2026-11-27";
    src = prev.fetchFromGitHub {
      owner = "linux-kdevops";
      repo = "fstests";
      rev = "70f5b53eae5b77f79034298f28e501800e0fa380";
      hash = "sha256-4cRYHf6K/6QRgt+wbkmbywX9bnXvVhMHMUSiCWBgqy0=";
    };
    # Newer xfstests needs pkg-config for autoconf macros.
    nativeBuildInputs = (prevAttrs.nativeBuildInputs or [ ]) ++ [ prev.pkg-config ];
    # gdbm.dev provides gdbm-ndbm.h which xfstests' configure
    # probes for to enable HAVE_DB; without it src/dbtest is not
    # built and tests like generic/010 are skipped with the
    # "src/dbtest not built" .notrun reason.
    #
    # liburing unlocks the io_uring probe in src/feature.c.
    # Without HAVE_LIBURING defined at compile time,
    # check_uring_support() returns 1 unconditionally and every
    # _require_io_uring callsite skips with
    # "kernel does not support IO_URING" — even when
    # CONFIG_IO_URING=y and the syscall is fully functional.
    # The nixpkgs xfstests recipe omits liburing from
    # buildInputs, so xfstests winds up never probing the kernel
    # regardless of the runtime configuration. Adding it here
    # lets autoconf detect liburing.h, sets HAVE_LIBURING, and
    # check_uring_support() actually calls io_uring_queue_init
    # against the running kernel.
    buildInputs = (prevAttrs.buildInputs or [ ]) ++ [
      prev.gdbm
      prev.liburing
    ];
    # The recipe replaces patchPhase wholesale and never applies `patches`;
    # apply them here, as stdenv's own patchPhase would.
    #
    # The recipe rewrites every /bin/true to a bare `true`, which in xfs/031's
    # mkfs protofile is a file to copy in, so mkfs fails to open it and the
    # test is skipped; give it coreutils' true. xfsprogs installs xfs_healer
    # under its own libexec, where common/config's /usr/libexec fallback
    # cannot find it.
    patchPhase = (prevAttrs.patchPhase or "") + ''
      for patch in $patches; do
        patch -p1 < "$patch"
      done
      substituteInPlace tests/xfs/031 --replace-fail ' 3 1 true' ' 3 1 ${prev.coreutils}/bin/true'
      substituteInPlace common/config \
        --replace-fail /usr/libexec/xfsprogs ${final.xfsprogs.out}/libexec/xfsprogs
    '';

    # The recipe installs the runtime tree (check, tests, common) but drops
    # doc/, so the canonical group registry tracked upstream in
    # doc/group-names.txt -- the group name to description mapping -- is absent
    # from the installed tree. Install it so a consumer can enumerate the
    # groups and their descriptions from the runtime package itself.
    #
    # The recipe's xfstests-check wrapper builds a run directory of symlinks
    # into the store, one level deep, but upstream `make install` leaves real,
    # writable files that tests rely on: tests with per-feature golden output
    # (ext4/001, generic/035, generic/050, xfs/021, 033, 071, 116, 216, 614,
    # 837) symlink <seq>.out next to the test script (_link_out_file in
    # common/rc), and generic/746 copies the run directory as file data,
    # then deletes some of the regular files it copied, of which a symlink
    # farm has none. Replace the symlinks with a writable copy of the tree
    # (25 MB). Anchored on the wrapper's unique exec line with --replace-fail
    # so a wrapper change in the recipe breaks this build instead of silently
    # dropping the fix. The proper home for this is the recipe's
    # wrapperScript; drop on the nixpkgs bump that carries it.
    #
    # nixpkgs' coreutils is one multi-call binary that picks its program by
    # the name it runs under, so generic/452's copy of ls, ls_on_scratch, is
    # no ls at all. Put coreutils built as separate programs first in PATH.
    postInstall = (prevAttrs.postInstall or "") + ''
      install -D --mode=0444 doc/group-names.txt $out/lib/xfstests/doc/group-names.txt
      substituteInPlace $out/bin/xfstests-check --replace-fail \
        'exec ./check "$@"' \
        'find . -maxdepth 1 -type l -delete
      cp --recursive '"$out"'/lib/xfstests/. .
      chmod --recursive u+w .
      export PATH=${prev.coreutils.override { singleBinary = false; }}/bin:$PATH
      exec ./check "$@"'
    '';
  });
}
