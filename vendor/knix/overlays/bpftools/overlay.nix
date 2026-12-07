# SPDX-License-Identifier: copyleft-next-0.3.1
#
# bpftool with its own BPF programs built in: `bpftool prog profile` and
# the process names of `bpftool prog show` are skeletons the Makefile
# builds only where it finds a clang for the BPF target and a kernel's
# BTF to write vmlinux.h from. The BTF is the nixpkgs kernel's; CO-RE
# moves the programs to the running one.
final: prev: {
  bpftools = prev.bpftools.overrideAttrs (old: {
    nativeBuildInputs = old.nativeBuildInputs ++ [
      final.llvmPackages.clang-unwrapped
      final.llvmPackages.llvm
    ];
    makeFlags = old.makeFlags ++ [
      "VMLINUX_BTF=${final.linux_latest.dev}/vmlinux"
    ];
  });
}
