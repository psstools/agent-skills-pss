# agent-skills-pss

agent-skills-pss teaches AI coding agents to write, review and test models in the
Accellera Portable Test and Stimulus Standard (PSS). It is a set of
[Agent Skills](https://agentskills.io): folders of instructions that an agent
such as Claude Code or Cursor reads when a task calls for them. It is for anyone
who uses a coding agent on PSS source, or wants to turn a device specification
into a PSS model with one.

```console
$ pip install agent-skills-pss
```

Then [make the skills visible to your agent](install.md), and ask:

> Create a PSS register model for the timer in docs/timer.md. Put it in src/pss.

## The skills

| Skill | Ask for it when you want to |
|---|---|
| [pss-language-ref](language-ref.md) | write PSS, check that it is legal, or understand a tool's error message |
| [pss-register-model-create](register-model.md) | turn a register table into a PSS register model |
| [pss-operation-model-create](operation-model.md) | turn a device specification into operations: start, stop, wait |
| [pss-coding-guidelines](coding-guidelines.md) | decide which file something goes in, and what it is called |
| [pssunit](pssunit.md) | write unit tests for a PSS model, run them and debug failures |

You do not have to name a skill. The agent picks one from its description;
naming it in the prompt makes the choice certain.

## About the examples

Four of the five skill pages follow one small device, an
[interval timer](timer.md), from its specification to tested PSS. The files and
replies come from a session with Claude Sonnet in which each prompt was given
together with the skill to use. The replies are shortened; the files were not
corrected by hand, apart from the path to the specification in their comments. Your agent will word things differently and may decide
differently, so review what it writes as you would a colleague's work.

The skills describe **PSS 3.1**, from the public review draft of August 2026.

```{toctree}
:maxdepth: 1
:caption: Getting started
:hidden:

install
timer
```

```{toctree}
:maxdepth: 1
:caption: Skills
:hidden:

language-ref
register-model
operation-model
coding-guidelines
pssunit
```

## Related tools

- [pssparser](https://psstools.github.io/pssparser/): checks PSS source. Give
  your agent access to it, so it can check what it writes.
- [pssc](https://psstools.github.io/pssc/): runs, tests and compiles PSS models.
  The pssunit skill needs it.
- [peakrdl-pss](https://psstools.github.io/peakrdl-pss/): generates a PSS
  register model from SystemRDL.
- [pssfmt](https://psstools.github.io/pssfmt/): formats PSS source.
- [All psstools projects](https://psstools.github.io/)
