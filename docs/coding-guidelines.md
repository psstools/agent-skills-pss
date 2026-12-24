# pss-coding-guidelines

Says where PSS source goes and what it looks like: which elements get a file of their
own, how folders and packages are named, how imports and comments are written, and
the order files are compiled in. It is one house style, not part of the PSS standard. Whether something is legal PSS is the
[language reference](language-ref.md)'s job.

The main rule is that a file holds one unit of behavior. Each component, action and
function has its own file; enums, structs and registers are grouped. The timer model
is laid out this way:

```text
src/pss/
├── timer_regs_pkg.pss            registers, one file for the bank
├── timer_types_pkg.pss           enums and structs
├── timer_cfg_pkg/                blocking or non-blocking build
├── timer_c.pss                   the component
└── timer_c/
    ├── functions/                one file for each operation
    │   ├── count_start.pss
    │   ├── count_stop.pss
    │   └── ...
    └── actions/
        └── count_a.pss
```

Each operation adds itself to the component with `extend`:

```{literalinclude} examples/timer/src/pss/timer_c/functions/count_stop.pss
:language: pss
:caption: src/pss/timer_c/functions/count_stop.pss
```

## Example

> Use the pss-coding-guidelines skill. Check that the files in src/pss follow the
> coding guidelines, and fix what does not.

The agent replied (shortened):

> The layout, naming, imports, file order and `initialize` follow them. Two comment
> fixes (rule 9):
> - `timer_c.pss`: the component had no doc comment of its own. Added one.
> - `timer_cfg_*.pss`: the "build exactly one" note was attached to the constant, so
>   it would be carried into generated code. I separated it and gave the constant a
>   real doc comment.

## Your own style

If your project has other rules, copy the skill folder into your project instead of
linking it, and edit its `SKILL.md`. The rules are numbered, so that a review can
refer to them.
