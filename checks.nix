# SPDX-License-Identifier: copyleft-next-0.3.1
{ pkgs, self }:
let
  # Sphinx with what docs/conf.py loads.
  docsPython = pkgs.python3.withPackages (ps: [
    ps.sphinx
    ps.sphinx-autobuild
    ps.sphinx-copybutton
    ps.sphinx-design
    ps.pydata-sphinx-theme
  ]);
  # What the checks run (docs/contributing/index.rst).
  checkers = [
    pkgs.git
    pkgs.python3
    pkgs.shellcheck
    pkgs.shfmt
    pkgs.black
    pkgs.ruff
    pkgs.pyright
    pkgs.nixfmt
    pkgs.pre-commit
    pkgs.stdenv.cc
    pkgs.clang-tools
    pkgs.checkmake
    pkgs.gawk
    pkgs.systemdMinimal
    pkgs.python3Packages.doc8
    pkgs.markdownlint-cli2
    pkgs.yamllint
    docsPython
  ];
in
{
  packages = checkers;

  checks = {
    lint =
      pkgs.runCommand "kdevops-ng-lint"
        {
          nativeBuildInputs = checkers ++ [
            self.packages.${pkgs.stdenv.hostPlatform.system}.dagu
          ];
        }
        ''
          cd ${./.}
          shellcheck --external-sources --source-path=SCRIPTDIR \
            scripts/check-style.sh scripts/commit-msg \
            scripts/docs scripts/serve scripts/check-profiles.sh \
            $(find tasks engines -type f ! -path '*/files/*' ! -name '*.yaml')
          shfmt --diff scripts/check-style.sh scripts/commit-msg \
            scripts/docs scripts/serve \
            scripts/check-profiles.sh tasks engines
          black --check monitors monitors/kmon scripts tests docs/conf.py
          ruff check --no-cache monitors monitors/kmon scripts tests
          HOME=$TMPDIR pyright
          HOME=$TMPDIR pyright monitors/kmon
          nixfmt --check flake.nix checks.nix $(find nix tasks -name '*.nix')
          for cf in monitors/*.c; do
            cc -fsyntax-only -Wall -Wextra "$cf"
            clang-format --dry-run --Werror "$cf"
            clang-tidy --quiet --extra-arg=-Wall --extra-arg=-Wextra "$cf"
          done
          checkmake --config=.checkmake monitors/Makefile
          python3 scripts/check-syntax.py \
            $(find tasks -name '*.awk') \
            pyrightconfig.json .markdownlint-cli2.jsonc \
            .agents/hooks.json ruff.toml
          udevadm verify $(find tasks -name '*.rules')
          doc8 docs
          markdownlint-cli2 '**/*.md'
          yamllint --strict .pre-commit-config.yaml .readthedocs.yaml \
            $(find engines tasks -name '*.yaml' -o -name '*.yml')
          HOME=$TMPDIR dagu --config engines/dagu/config.yaml validate \
            $(find engines/dagu/dags -name '*.yaml')
          # Through bash: no build sandbox has the /usr/bin/env of the
          # script's shebang.
          bash scripts/check-profiles.sh
          touch $out
        '';

    tests =
      pkgs.runCommand "kdevops-ng-tests"
        {
          nativeBuildInputs = [
            pkgs.git
            # What engines/dagu/facts writes a list with.
            pkgs.jq
            pkgs.python3
          ];
        }
        ''
          cd ${./.}
          python3 -m unittest discover --start-directory tests
          touch $out
        '';

    # Sphinx with its warnings as errors, as scripts/docs runs it.
    docs =
      pkgs.runCommand "kdevops-ng-docs"
        {
          nativeBuildInputs = [ docsPython ];
        }
        ''
          sphinx-build --fail-on-warning --builder html ${./.}/docs $out
        '';
  };
}
