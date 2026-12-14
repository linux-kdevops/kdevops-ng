# NCCL 2.32.7-1 does not fetch under nixpkgs' hash: GitHub fills a file of
# the archive from `git describe`, and that line has changed. The tag
# still names commit 351f33fd. nixpkgs' 2eb0827ef08f drops that line.
_: prev: {
  _cuda = prev._cuda.extend (
    _: cuda: {
      extensions = cuda.extensions ++ [
        (_: cudaPrev: {
          nccl = cudaPrev.nccl.overrideAttrs (
            old:
            prev.lib.optionalAttrs (old.version == "2.32.7-1") {
              src = old.src.overrideAttrs {
                outputHash = "sha256-KOZdtcINYsXe25MW22hYAVpSZ22OXI8qTeEddUTCrZ0=";
              };
            }
          );
        })
      ];
    }
  );
}
