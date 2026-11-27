# SPDX-License-Identifier: copyleft-next-0.3.1
#
# pynfs: Python-based NFSv4 protocol conformance tests.
#
# Upstream: https://github.com/linux-nfs/pynfs
#
# pynfs is cloned and driven by the consumer's own tooling. This
# module supplies only the Python runtime and ply parser-generator
# the harness imports, plus the NFS userland the scripts shell out
# to for server-side fixtures. A built pynfs tree is
# available as a custom package in this flake (pkgs/pynfs/package.nix) but
# is not installed by default to avoid duplicating the consumer's
# own checkout.
{ pkgs, ... }:
{
  environment.systemPackages = with pkgs; [
    python3
    python3Packages.ply

    nfs-utils
  ];
}
