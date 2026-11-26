.. SPDX-License-Identifier: copyleft-next-0.3.1

=======
Engines
=======

A :term:`workflow <Workflow>` orders :term:`tasks <Task>`. It says which
tasks run, in what order, which earlier task's output each one takes,
and how many times a task runs again. A workflow is written for one
:term:`engine <Engine>`, in that engine's language. It holds no command
of a :term:`tool <Tool>`, because the tasks hold those commands. A
workflow for another engine therefore writes the control flow again and
nothing more. The workflows of each engine are under ``engines/``, in a
directory named for the engine.

.. toctree::
   :maxdepth: 1

   dagu
