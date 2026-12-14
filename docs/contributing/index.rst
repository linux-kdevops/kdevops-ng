.. SPDX-License-Identifier: copyleft-next-0.3.1

============
Contributing
============

Patches go to ``kdevops@lists.linux.dev``. The rules that a change follows and
is reviewed against are in :src:`designs`:

- :src:`designs/principles.md`;
- :src:`designs/tasks.md`, for a :term:`task <Task>`;
- :src:`designs/units.md`, for the unit and the record of a task;
- :src:`designs/workflows.md`, for a :term:`workflow <Workflow>`;
- :src:`designs/writing.md`, for a commit, a page and a comment.

.. toctree::
   :maxdepth: 1

   vendor

.. _requirements-contributing:

Requirements
============

The checks are written in `Bash`_ and in `Python`_ 3.11 or later.
:cmd:`shellcheck`, :cmd:`shfmt`, `black`_, `ruff`_ and `pyright`_ lint them.
`Sphinx`_ builds the pages, and :cmd:`doc8` checks that the pages fit in 80
columns (:doc:`/getting-started/requirements`):

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :caption: host
         :class: cmd-host

         $ sudo apt install python3 shellcheck shfmt black ruff pre-commit yamllint
         $ sudo apt install python3-sphinx python3-pydata-sphinx-theme \
             python3-sphinx-copybutton python3-sphinx-design \
             python3-sphinx-autobuild python3-doc8

   .. tab-item:: Fedora
      :sync: fedora

      .. code-block:: console
         :caption: host
         :class: cmd-host

         $ sudo dnf install python3 ShellCheck black ruff pre-commit yamllint
         $ sudo dnf install python3-sphinx python3-pydata-sphinx-theme \
             python3-sphinx-copybutton python3-sphinx-design \
             python3-sphinx-autobuild

   .. tab-item:: Ubuntu
      :sync: ubuntu

      Most of these packages are in ``universe``:

      .. code-block:: console
         :caption: host
         :class: cmd-host

         $ sudo add-apt-repository universe
         $ sudo apt install python3 shellcheck shfmt black pre-commit yamllint
         $ sudo apt install python3-sphinx python3-pydata-sphinx-theme \
             python3-sphinx-copybutton python3-sphinx-design \
             python3-sphinx-autobuild python3-doc8

None of the three distributions packages pyright. `Fedora`_ has no shfmt
package and no doc8 package, and `Ubuntu`_ has no ruff package. The `Nix`_
shell has all of these tools.

.. _contributing-checks:

Checks
======

Three scripts check a change against those rules:

.. code-block:: console
   :class: cmd-host

   $ scripts/check-style.sh       # the tree and the last commit
   $ scripts/check.py             # each commit of a range
   $ python3 -m unittest discover --start-directory tests

:src:`scripts/check-profiles.sh` checks the kernel profiles against the
catalog, and the catalog against the fragments that the vendored kfragments
carries.

With Nix, one command runs the linters, the tests and the build
of these pages, each with the flake's pinned :term:`tools <Tool>`:

.. code-block:: console
   :class: cmd-host

   $ nix flake check

:src:`.pre-commit-config.yaml` runs :src:`scripts/check-style.sh`, the
per-filetype linters on staged files, the commit-message check and
``nix flake check`` before a push, using the host's or Nix shell's tools
(never downloading external hook repos). Install the Git hooks once:

.. code-block:: console
   :class: cmd-host

   $ pre-commit install --hook-type pre-commit --hook-type commit-msg \
       --hook-type pre-push
   $ pre-commit run --all-files

Documentation
=============

These pages are reStructuredText, built with :cmd:`sphinx-build`:

.. code-block:: console
   :class: cmd-host

   $ scripts/docs                 # render to docs/_build/html
   $ scripts/serve --port 8001    # serve on 127.0.0.1:8001, and render on save

To keep the live server running under your service manager, link
:src:`units/user/sphinx-autobuild@.service` and start an instance for the
:term:`checkout <Checkout>`:

.. code-block:: console
   :class: cmd-host

   $ systemctl --user link --force \
       "$(realpath units/user/sphinx-autobuild@.service)"
   $ systemctl --user enable --now \
       "sphinx-autobuild@$(systemd-escape --path "$PWD").service"

To change the listening port, set ``PORT`` in a systemd drop-in for the unit.

:src:`scripts/docs` fails on a warning, and :cmd:`doc8` checks that the pages
fit in 80 columns:

.. code-block:: console
   :class: cmd-host

   $ doc8 docs

.. _Bash: https://www.gnu.org/software/bash/
.. _black: https://black.readthedocs.io
.. _Fedora: https://docs.fedoraproject.org/en-US/releases/rawhide/
.. _Nix: https://nixos.org
.. _pyright: https://microsoft.github.io/pyright/
.. _Python: https://www.python.org
.. _ruff: https://docs.astral.sh/ruff/
.. _Sphinx: https://www.sphinx-doc.org
.. _Ubuntu: https://wiki.ubuntu.com/Releases
