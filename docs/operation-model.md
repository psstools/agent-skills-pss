# pss-operation-model-create

Finds out what a device can be asked to do, and writes those operations as PSS
functions and actions. Callers then use `count_start` and `count_wait`, and never
touch a register.

It works from a specification, RTL or an existing testbench, and covers what tends
to go wrong: operations that are too small or too large, how each one reports that
it has finished, and what a blocked caller waits on.

## Example

> Use the pss-operation-model-create skill. Create an operation model for the timer
> in docs/timer.md, on top of the register model. I need to start it, stop it, and
> wait for it to expire.

The agent wrote a component and one file for each operation. Polling and waiting:

```{literalinclude} examples/timer/src/pss/timer_c/functions/count_check.pss
:language: pss
:caption: src/pss/timer_c/functions/count_check.pss
```

```{literalinclude} examples/timer/src/pss/timer_c/functions/count_wait.pss
:language: pss
:caption: src/pss/timer_c/functions/count_wait.pss
```

And replied (shortened):

> | You need | Call | Build |
> |---|---|---|
> | start | `count_start(ticks, prescale)` | both |
> | stop | `count_stop()` | both |
> | poll | `count_check()` → EXPIRED / STOPPED / PENDING | both |
> | wait | `count_wait()`, or `count()` to start and wait | blocking |
> | acknowledge | `expiry_clear()` | both |
>
> **Please confirm before relying on the wait:** it assumes your environment sees
> `irq` go high and calls `notify_irq()`. If nothing delivers it, `count_wait()`
> hangs; use the non-blocking calls instead.
>
> Open questions about the spec:
> 1. What does a count with LOAD = 0 do?
> 2. What does writing EN = 1 while running do?

"Build" is a choice the skill asks for: a **blocking** build for environments that
can wait, such as a UVM bench, and a **non-blocking** one for those that can only
poll. Answer the open questions before you use the model; the specification does
not.

## Next

[Test the operations](pssunit.md), or browse
[all the files](https://github.com/psstools/agent-skills-pss/tree/main/docs/examples/timer/src/pss).
