# pss-register-model-create

Turns a register description (a datasheet, a table, RTL or IP-XACT) into a PSS
register model: the fields, the registers, the bank that holds them and their
offsets.

It works in steps: choose the source of truth, list every register and field, decide
what PSS can express, group the registers, then bind and verify. Its first question
is whether the model should be written by hand at all. If you have SystemRDL, it
says to generate the model instead, for example with
[peakrdl-pss](https://psstools.github.io/peakrdl-pss/).

## Example

> Use the pss-register-model-create skill. Create a PSS register model for the
> timer in docs/timer.md. Put it in src/pss.

The agent wrote one file from the [timer specification](timer.md):

```{literalinclude} examples/timer/src/pss/timer_regs_pkg.pss
:language: pss
:caption: src/pss/timer_regs_pkg.pss
```

And replied (shortened):

> Things PSS cannot express, recorded as comments:
> - Don't do read-modify-write on STATUS (write-1-to-clear).
> - Don't do read-modify-write on CTRL while the timer runs: hardware may clear EN
>   between the read and the write, and the write-back would restart the timer.
>
> Not verified: there is no RTL to cross-check the layout against, and I haven't run
> a read-back test.

The skill tells the agent to look for hazards like these: a register model has no place
to state them, except in comments.

## Next

[Create the operation model](operation-model.md) that uses these registers.
