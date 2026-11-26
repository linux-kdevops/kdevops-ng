.. SPDX-License-Identifier: copyleft-next-0.3.1

=================
Vendored projects
=================

:src:`vendor/kfragments` is a copy of `kfragments`_, kept with `git-subrepo`_.
With the copy, you can make and test a fix in this repository, as an ordinary
commit, before upstream takes the fix. kfragments holds fragments of a Linux
configuration, one file per feature (:ref:`kernel-configuration`).

``vendor/<name>/.gitrepo`` records four values: the upstream ``remote``, its
``branch``, the ``commit`` that the copy was last synced with, and the pull
``method``. A change under ``vendor/<name>/`` is a commit that touches only
that directory. The commit follows that project's rules, which are in its
``AGENTS.md`` and share this project's commit rules
(:src:`designs/writing.md`). Only the commit that adds a project also wires
the copy into this project. :cmd:`git subrepo` ``pull`` takes upstream's new
commits, and commits the files and ``.gitrepo`` as one commit:

.. code-block:: console
   :caption: host
   :class: cmd-host

   $ git subrepo clone <remote> vendor/<name> --branch main   # add a copy
   $ git subrepo status                      # each subrepo and its pin
   $ git subrepo pull vendor/kfragments      # take upstream's new commits
   $ git subrepo push vendor/kfragments      # send the local ones upstream
   $ git format-patch --relative=vendor/kfragments \
       <commit>..HEAD -- vendor/kfragments   # or mail them instead

The :ref:`checks <contributing-checks>` skip ``vendor/``. Each vendored
project follows its own checklist, which for kfragments is
:src:`vendor/kfragments/docs/verification.md`.

.. _requirements-vendor:

Requirements
============

You need git-subrepo to add a project to ``vendor/``, and to keep the copy in
step with its upstream:

.. tab-set::
   :sync-group: distro

   .. tab-item:: Debian
      :sync: debian

      .. code-block:: console
         :class: cmd-host

         $ sudo apt install git-subrepo

   .. tab-item:: Fedora
      :sync: fedora

      `Fedora`_ ships no git-subrepo. Clone it and source its ``.rc`` from your
      shell's startup file:

      .. code-block:: console
         :class: cmd-host

         $ git clone https://github.com/ingydotnet/git-subrepo.git \
             ~/src/git-subrepo

      .. code-block:: diff
         :caption: ~/.bashrc

         --- a/.bashrc
         +++ b/.bashrc
         +source ~/src/git-subrepo/.rc

   .. tab-item:: Ubuntu
      :sync: ubuntu

      git-subrepo is in ``universe``:

      .. code-block:: console
         :class: cmd-host

         $ sudo add-apt-repository universe
         $ sudo apt install git-subrepo

The `Nix`_ shell includes git-subrepo.

.. _Fedora: https://docs.fedoraproject.org/en-US/releases/rawhide/
.. _git-subrepo: https://github.com/ingydotnet/git-subrepo
.. _kfragments: https://github.com/linux-kdevops/kfragments
.. _Nix: https://nixos.org
