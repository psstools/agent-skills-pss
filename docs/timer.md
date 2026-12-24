# The example device

The skill pages use this specification of an interval timer. It is short, but has
what makes real devices hard to model: a write-1-to-clear register, a bit the
hardware clears by itself, and questions it does not answer.

```{literalinclude} examples/timer/spec.md
:language: markdown
```

The finished model and its tests are in the
[repository](https://github.com/psstools/agent-skills-pss/tree/main/docs/examples/timer).
