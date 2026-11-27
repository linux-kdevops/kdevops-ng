# SPDX-License-Identifier: copyleft-next-0.3.1
# The developer's home at its host path, as root's, and the guests' key
# (designs/guests.md, 1a). The host input holds the two files that
# tasks/knix/closure writes, home and authorized_keys.
{ lib, host, ... }:
let
  home = lib.fileContents "${host}/home";
  # Read-only and empty, as tasks/libguestfs/customize mounts them.
  masked = {
    fsType = "tmpfs";
    options = [
      "ro"
      "nosuid"
      "nodev"
      "mode=0555"
    ];
  };
in
lib.optionalAttrs (!builtins.pathExists "${host}/none") {
  fileSystems.${home} = {
    device = "home";
    fsType = "virtiofs";
  };
  # The host's keys, the units its manager starts, and its builds, which
  # link the host's libraries.
  fileSystems."${home}/.ssh" = masked;
  fileSystems."${home}/.config/systemd" = masked;
  fileSystems."${home}/.local/share/systemd" = masked;
  fileSystems."${home}/.local/lib" = masked;
  users.users.root.home = lib.mkForce home;
  users.users.root.openssh.authorizedKeys.keyFiles = [ "${host}/authorized_keys" ];
  # Otherwise sshd trusts the keys in the home, the host's.
  services.openssh.authorizedKeysInHomedir = false;
}
