# SPDX-License-Identifier: copyleft-next-0.3.1
#
# tgt's SSC backend serves a file as a tape. It rejects ERASE, answers a
# read at end of data so that Linux's st takes the read for a full one, and
# spaces back over filemarks to the wrong block, so xfsdump can neither
# erase the tape, nor write to a blank one, nor append a dump. Fix the
# three, as tape drives behave.
final: prev: {
  tgt = prev.tgt.overrideAttrs (prevAttrs: {
    patches = (prevAttrs.patches or [ ]) ++ [
      ./patches/tgt-ssc-erase-end-of-data.patch
      ./patches/tgt-ssc-space-back-filemarks.patch
    ];
  });
}
