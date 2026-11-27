# SPDX-License-Identifier: copyleft-next-0.3.1
#
# The NVIDIA driver the gpu profile ships. nvidia-open-src is the source of
# its kernel modules, so the two stay one release. Releases before 615.78.08
# do not build their open modules against Linux 7.3 with CONFIG_CGROUP_DMEM,
# and nixpkgs still ships 615.71.09, so the release is declared here through
# nixos-unstable's own mkDriver.
#
# Source: https://github.com/NVIDIA/open-gpu-kernel-modules
{ pkgsUnstable }:

pkgsUnstable.linuxPackages.nvidiaPackages.mkDriver {
  version = "620.73.04";
  sha256_64bit = "sha256-tfLi1dqENbMlOTBAFbib9+si/grsjNaQW3puip+bjxs=";
  sha256_aarch64 = "sha256-45QZFS3Hs9hN4tKRrfmripADVpZQqksB7pAEZaS+XkA=";
  openSha256 = "sha256-+GPU2bXC/QWZTt0eH3dTvI0bMAta1GCdU2WFI4E4LWE=";
  settingsSha256 = "sha256-Wrv0F7Eo9X/0Xv5DclI9aIe3FcRtbu9okQJuWBjL8es=";
  persistencedSha256 = "sha256-QOndl1q7veD5aB6AfEe0/K2QHR8+ftLsei/aQrUCN3Q=";
}
