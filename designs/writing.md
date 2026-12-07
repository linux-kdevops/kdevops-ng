<!-- SPDX-License-Identifier: copyleft-next-0.3.1 -->

# Writing commit messages, docs and comments

kdevops-ng is reviewed the way the kernel is, so its prose follows how the
kernel's own maintainers write. The rules below are the ones the kernel's
process documents state, and the numbers come from a sample of the 200
latest non-merge commits by each of 15 maintainers at Linux v7.3-rc7: Linus
Torvalds, Greg Kroah-Hartman, Thomas Gleixner, Andrew Morton, Ingo Molnar,
Christoph Hellwig, Jens Axboe, Darrick J. Wong, Dave Chinner, Theodore
Ts'o, Kees Cook, Jonathan Corbet, Paolo Bonzini, Jakub Kicinski and Al
Viro.

## Commits

A commit makes one change; a spelling fix does not ride along with code.
What corrects a commit not yet pushed is folded into it, a rename
included: no commit fixes up another. No message, page or example names
an earlier tree, a series or a branch: an example uses a placeholder.
Its subject is `subsystem: summary` in the imperative, at most 75
characters, the subsystem naming the area changed (`docs`, `designs`,
`kdevops-ng` for the project as a whole). Its body is plain paragraphs
wrapped at 75 columns, with no list, carrying only what the diff does not
show.

The message closes with a `Signed-off-by` in your Git identity, a
person's, who answers for the change under the
[Developer Certificate of Origin]. A change that carries another
person's work names them in a `Co-developed-by`, followed at once by
their own `Signed-off-by`, above yours, as [submitting-patches.rst]
asks. No trailer marks the use of a tool. A message names a tool only
when the tool found the problem the commit fixes.

## Commit messages

What goes into the body comes from [submitting-patches.rst] and the
[tip tree] handbook:

- Lead with the problem, then its effect a developer would see, then the
  change in plain words. 86% of the sampled bodies open with context, not
  with the change.
- Say why, for a reader years later. The body should make sense to someone
  who never saw the discussion. Give numbers for a performance or size
  claim, and name what the change costs.
- Write in the imperative and do not narrate the patch. Give orders to the
  code base ("make xyzzy do frotz"); never open with the patch or the
  commit as the subject (maintainers do, in 0.2% of commits), and never
  retell the diff. Code is not a character either: "Cancel the worker"
  rather than "we make the handler cancel the worker".
- Keep it short. The median body is 6 lines (46 words), the upper quartile
  12, and only 5% use a list. One problem per commit; a long body is a
  sign the commit should be split.
- Cite a commit by its first 12 characters and its subject, and summarise
  a discussion rather than only linking it. Trim a log or a backtrace to
  the lines that show the problem.
- Name functions with parentheses, `foo()`, in the subject and the body,
  and commands, options and paths in plain text, without backticks.

### Examples

Read two before writing, with `git -C <linux> show --no-patch <hash>` in
any Linux clone; a list of banned words on its own mostly teaches a writer
to reach for a synonym.

- `43a1e3744548` (Linus Torvalds): a bug fix: the problem, why the obvious
  code missed it, the chosen fix and the alternative it rejects.
- `0e65cd9e5d41` (Paolo Bonzini): a preventive fix that says plainly
  nothing was observed, and why it is still right.
- `c793bbfc4a0a` (Thomas Gleixner): context, problem and fix in three
  short paragraphs, the tip tree's order.
- `a92193c91e88` (Jens Axboe): a regression fix whose evidence is a
  trimmed KASAN report.
- `ab1c416d2377` (Darrick J. Wong): names the tool that found the bug, and
  why the simple fix is enough.
- `c01e6df60e7b` (Christoph Hellwig): a feature: why it is useful, then
  its one design decision and the alternative.
- `12c84dd4d308` (Theodore Ts'o): a feature in five lines.
- `3ed403bbc967` (Thomas Gleixner): a cleanup in two sentences of reason
  and one order.
- `f2e65e4e5b4b` (Jonathan Corbet): a documentation fix: what the text
  claimed, why that is wrong, the change.
- `a5beeb64f226` (Al Viro): a comment-only commit whose body explains the
  locking it documents.
- `ac059ae422d7` (Ingo Molnar): a build fix with the compiler error and
  the bisect result, ending "Build tested only".
- `9db03d2116ab` (Jens Axboe): a revert that admits the wrong assumption
  and names the user it broke.
- `761e015e5a54` (Christoph Hellwig): a performance fix that says what
  must stay and which regression it ends.
- `d681d7ef617e` (Linus Torvalds): a merge: why it is merged now.

## Comments and docstrings

From the commenting sections of [coding-style.rst], the [tip tree]
handbook and the [KVM x86] handbook:

- Say what and why, never how. Write the code so that how it works is
  plain; a comment that repeats it is noise, and a comment cannot rescue
  code that is hard to read.
- Comment what would tempt a wrong cleanup: a barrier, a lock rule, an
  ordering that looks arbitrary. An assertion beats a comment where one
  can say it.
- Do not document the obvious. No comment that only names the next line's
  operation, no docstring that repeats the signature, and no history
  ("added", "fixed"): history belongs in git.
- Write in the imperative, without pronouns, with sentences that start
  with a capital letter.

Why a change was made goes in its commit body, not in a comment.

A comment in the code holds one reason, in at most three lines, above
the line it explains. What a task does belongs to its `##` header and
its page in `docs/`, a design's reasons to `designs/`, and how a tool
works to the tool's manual: a comment that repeats one of them is cut,
and so is one that only names a page or a rule's number, since the rule
is already written there. A comment in a task explains one argument, or
one line whose removal breaks a run. A draft model writes the whole chain of
consequences; keep the one link a reader cannot see in the code:

```sh
# The record lies under the Message-ID, since a series is recorded before
# it applies to any commit, and krecord reads it from a file. From the
# thread it writes the series' subject, author and date beside the record.
```

`--message-id-file` already says krecord reads a file, and the page of
the b4 tasks says what it writes. What is left:

```sh
# A series has no commit until it applies, so its record lies under the
# Message-ID.
```

The test is to delete the comment: if no reason is lost, it stays
deleted. A reason goes too when the code already carries it, in an
option, a variable's name or a unit's setting, and when the comment
beside it gives it already: a reason is said once, where a reader meets
it first. A comment over a value says why that value, never the value.

## Terms, headings and labels

A thing that has a name is called by it. A developer says "command
line", "resource usage" and "record paths", so a page, a heading and a
label say the same, and not a clause that describes the thing: "The
line that ran", "What a run took", "Where records go". A draft model
writes such clauses when it is kept from its usual words: it describes
the thing where it should name it. A pattern refuses the opening word
and the relative clause of a heading; a label and a sentence still pass
every pattern. The tests:

- Would a developer type the heading into a search box, or meet it in
  the manual of another project? "Systemd unit of a task" passes, "The
  unit a task runs in" does not.
- A heading or a label is a noun phrase naming its subject ("Record
  paths", "Device attributes") or, over steps, the task in the
  imperative ("Run a series against its base"). It does not open with
  a question word ("What", "Where", "How"), an article or a possessive,
  and hangs no relative clause on its noun ("the series a commit is
  of").
- A sentence names both sides of a comparison: "the series' queue next
  to the base's queue", not "the series' beside its base's". A
  possessive with no noun after it, and "its" at the head of a label,
  send the reader back to find what is meant.
- Where a check or a rule refuses a word, take the field's plain term,
  not a paraphrase of the refused one.

## Sentences

A page can pass every pattern and still read as generated. When a draft
model avoids padding, it often compresses instead. It packs three or
four facts into one sentence and drops the words that say who acts and
what a pronoun means. The reader then has to rebuild the sentence. The
rules below undo that compression. Each one comes with a sentence from
`docs/` and its rewrite.

Give one fact to a sentence. A chain of clauses joined by colons, commas
and "so" makes each clause depend on the one before it. Split the chain
into sentences, or into a list when the facts are parallel:

> No distribution ships Dagu. kdevops-ng runs a branch of it,
> `kdevops-ng/main`, with the changes Dagu's upstream has not merged
> yet: the running step and its output in `dagu start`, the tree of a
> run's steps as it ends, and a parameter that keeps its JSON type.

Rewritten:

> No distribution packages Dagu, so kdevops-ng runs its own branch,
> `kdevops-ng/main`. The branch carries three changes that upstream
> Dagu has not merged yet: (a list follows, one change to an item)

Name what a numeral or a pronoun stands for. "Four are supported", "the
preferred one", "of each" and "that build" send the reader back to find
the noun. Write the noun again:

> Four are supported: Debian testing, Fedora Rawhide, the development
> release of Ubuntu, and Nix with nixpkgs' unstable branch. Nix is the
> preferred one, for reproducibility: it pins every tool, so two hosts
> run the same build of each, and a record names that build.

Rewritten:

> kdevops-ng supports four host distributions: Debian testing, Fedora
> Rawhide, the Ubuntu development release, and Nix on the nixpkgs
> unstable branch. Nix is recommended because it pins the version of
> every tool. Two hosts then use identical builds of each tool, and
> every record identifies those builds.

Say who acts. The subject is kdevops-ng, a task, a workflow or the
reader, never "we". A sentence whose subject is a count or a quality
("Four things keep that variation small") hides the agent:

> Two runs of one kernel never measure the same number, so a difference
> means something only next to the variation among the runs of each
> side. Four things keep that variation small, or keep it from passing
> for a change:

Rewritten:

> Two runs of the same kernel never give exactly the same
> metrics. A difference between the base and the series therefore
> means something only when it is larger than the variation between
> runs of one kernel. kdevops-ng takes four measures to keep that
> variation small, or to keep it from being mistaken for a change:

Use the plain word over a project verb. A test whose verdict differs
between the base and the series "changed verdict", not "turned". A task
"writes the records", not "files" them. "Set against", "lies under" and
"is of" become "compared with", "is stored under" and "belongs to". A
task, an option or a tool keeps its own name in a literal, so `turned`
stays the name of the task:

> One run of a test on each kernel is one sample of each. Once both
> groups ended, `series-machine` asks the records which tests the series
> turned, and runs them all again on both kernels, `confirm` times, 10
> unless you say otherwise. Each pass files and commits its records,
> and `confirm=0` runs none.

Rewritten:

> Each test runs once on the base kernel and once on the series kernel,
> which gives one sample per kernel. When both groups have finished,
> `series-machine` asks the records which tests changed verdict between
> the base and the series. A test changes verdict when it fails on the
> base and passes on the series, or the reverse. `series-machine` runs
> those tests again on both kernels, `confirm` times, which defaults to
> 10. After each pass it writes the records and commits them. With
> `confirm=0`, no test runs again.

End a sentence on its fact. A last clause that restates the sentence as
a maxim ("and a record names that build") either becomes a sentence of
its own with a subject, as in the second pair, or is deleted.

## Documentation

From the kernel's [doc guide]: keep the markup simple, update the content
and not only the formatting, and write for every reader, including one who
arrives from a search with no context.

A page starts with its SPDX line, wraps its prose at 80 columns, and
states each fact once: a second page that needs the fact links to the
first.

`docs/` says what exists, for whoever uses kdevops-ng. Its pages are
reStructuredText, built with Sphinx (`scripts/docs`, which fails on a
warning):

- Headings take the kernel's adornments: `=` with an overline for the
  title, `=` for chapters and `-` for sections, in sentence case.
- Commands go in a `.. code-block:: console`, each after a `$` prompt, and
  a literal in double backticks. A command takes its tool's long options,
  as a task's do (`designs/tasks.md`, section 5).
- A command that installs a file or a directory, as `ln`, `mkdir` or `cp`
  does, takes `--verbose`, so its output shows what it installed.
- A block of commands run on the host carries `:class: cmd-host`, and
  one run in a guest, or of output a guest printed, `:class: cmd-guest`.
  The class draws a rail in the kind's colour. Only the first block of
  each kind on a page is captioned, `host` or `guest`. Where a command
  runs decides, not its prompt, and a file's content is neither.
- A file the reader writes is a code block of its content, captioned with
  its path, which a button copies. No command that prints a file or pipes
  text into one stands for it.
- A change the reader makes to a file is a `diff` code block of the
  lines, captioned with the file's path, as `git diff` prints it. No
  `sed` or other command that edits the file stands for it.
- A command is linked with the `:cmd:` role, which takes its manual from
  the `cmd_links` table of `docs/conf.py`, and a path of this repository
  with `:src:`. An unknown command or a missing path fails the build.
- Another page is linked with `:doc:` and a labelled section with `:ref:`,
  never by its path.
- The first mention on a page of an upstream project, tool or service is
  linked to its manual or source, by a named target at the foot of the
  page. Later mentions stay plain.
- The first mention on a page of a term of `docs/terms.rst` is linked to
  it with `:term:`, in whatever form the sentence takes:
  ``:term:`tasks <Task>` ``. Later mentions stay plain, and a word used in
  another sense than the glossary's is not linked.

## Checks

`scripts/check-prose.py` refuses the phrasing these maintainers almost
never write. The script holds the patterns and the rates measured for
them. It reads a commit message (`--message`), a commit's message with the
prose the commit adds (`--commit`), or whole files (`--file`). Prose is a
Markdown or reStructuredText file outside its code blocks, and the
comments and docstrings of code. By kind:

- Refused: the vocabulary of generated text, the patch or commit as the
  subject of a sentence, en and em dashes, filler openers and summary
  headings, a list in a commit body, a heading that opens with a
  question word, an article or a possessive, or hangs a relative clause
  on its noun, and, in comments, history words, lines that only name an
  increment or decrement, and a block of more than three lines past the
  file's header.
- Warned: inflated words, connective openers, padding such as a long way
  of saying "to", and, in comments, openers that restate the code or
  describe "this function" or a "helper". A warning prints and passes; a
  maintainer writes these now and then.

Some words stay off the list on purpose: robust, utilize, various and
properly appear in maintainer commits as often as anywhere else, so
refusing them would refuse good writing.

`scripts/check-style.sh` refuses, in the tracked files, trailing
whitespace, a carriage return, a missing final newline, and a file that
can carry a comment and has no SPDX line in its first two lines, and a
task's or a workflow's header of more than six lines of prose. On HEAD
it refuses a trailer that marks the use of a tool and a last
`Signed-off-by` that is not the committer's, and runs the prose check on
HEAD's message and on what HEAD adds.

`scripts/commit-msg` is the commit-msg hook. It runs the trailer and prose
checks on a message before the commit lands. Link it once:

```sh
ln --symbolic --verbose --relative scripts/commit-msg \
    "$(git rev-parse --git-path hooks)/commit-msg"
```

`scripts/check.py` runs `check-style.sh` on each commit of a range, each
in a worktree of its own and with that commit's own scripts. With no range
it takes the commits since `upstream/main`, or `origin/main`.

## Second reader

A pattern cannot tell whether a comment restates its code, or whether a
body gives the problem before the fix. That takes a reader. A writer
reviewing their own draft cuts less than a second reader does, so
for anything longer than a few lines, give the draft to a reader who did
not write it: a colleague, or a model in a fresh context. Hand it this
page, the draft, the diff, and this brief:

```text
You are the editor, not the author. Read designs/writing.md and two of
its example commits. For the draft below, list every sentence that
restates the diff, narrates the patch, explains how rather than why, or
could be deleted without loss, then give the shortest version that keeps
every fact a reviewer needs. Then list every sentence that breaks a rule
of its "Sentences" section: facts chained with colons and commas, a
numeral or pronoun whose noun is missing, no agent, a project verb, a
closing maxim. Rewrite each one, even if the rewrite is longer. Keep
technical terms, numbers and commit references exactly. Do not add a
fact.
```

[Developer Certificate of Origin]: https://developercertificate.org/
[submitting-patches.rst]: https://docs.kernel.org/process/submitting-patches.html
[tip tree]: https://docs.kernel.org/process/maintainer-tip.html
[coding-style.rst]: https://docs.kernel.org/process/coding-style.html
[KVM x86]: https://docs.kernel.org/process/maintainer-kvm-x86.html
[doc guide]: https://docs.kernel.org/doc-guide/sphinx.html
