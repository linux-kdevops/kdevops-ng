# SPDX-License-Identifier: copyleft-next-0.3.1
# The developer's home at its host path, as root's, and the guests' key
# (designs/guests.md, 1a). The host input holds the two files that
# tasks/knix/host writes, home and authorized_keys.
{
  lib,
  pkgs,
  host,
  ...
}:
let
  home = lib.fileContents "${host}/home";
  # A suite's install, with the commit and where to read it, the two
  # files tasks/krecords/files/facts reads of it, as the disk's tasks write them.
  suite =
    name: pkg: dir:
    let
      rev = pkg.src.rev or pkg.src.dirtyRev or "";
    in
    pkgs.runCommand "local-${name}" { } ''
      mkdir $out
      ln --symbolic ${pkg}/${dir}/* $out/
      echo ${lib.substring 0 12 rev} >$out/version
      echo ${
        lib.optionalString (
          pkg.src ? gitRepoUrl && pkg.src ? rev
        ) "${lib.removeSuffix ".git" pkg.src.gitRepoUrl}/commit/${rev}"
      } >$out/url
    '';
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
  # The host's keys, and the units its manager starts.
  fileSystems."${home}/.ssh" = masked;
  fileSystems."${home}/.config/systemd" = masked;
  fileSystems."${home}/.local/share/systemd" = masked;
  # The tasks run a suite from its path there, and the host's builds link
  # the host's libraries.
  fileSystems."${home}/.local/lib" = {
    device = "${pkgs.linkFarm "local-lib" {
      blktests = suite "blktests" pkgs.blktests "blktests";
      pynfs = suite "pynfs" pkgs.pynfs "lib/pynfs";
      xfstests = suite "xfstests" pkgs.xfstests "lib/xfstests";
    }}";
    fsType = "none";
    options = [
      "bind"
      "ro"
    ];
  };
  users.users.root.home = lib.mkForce home;
  users.users.root.openssh.authorizedKeys.keyFiles = [ "${host}/authorized_keys" ];
  # Otherwise sshd trusts the keys in the home, the host's.
  services.openssh.authorizedKeysInHomedir = false;
}
