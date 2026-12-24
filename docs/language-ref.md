# pss-language-ref

A PSS language reference arranged for an agent: it finds the rule for the line it is
about to write without reading the whole standard. It contains:

- a page for each area of the language, from components and actions to coverage and
  registers, with references to the clauses of the standard;
- guides that start from the task ("something exclusive or limited in number", "a
  test that does X, then Y");
- what a PSS checker finds and what it misses, and a review checklist;
- complete example models.

The other skills use it whenever they write PSS.

## Example

> Use the pss-language-ref skill. Is this legal PSS? If not, fix it.

```{literalinclude} examples/review/burst.pss
:language: pss
```

The agent replied (shortened):

> No, it isn't legal. There are three problems:
>
> 1. **`message` and `LOW` need `import std_pkg::*;`.**
> 2. **The `channels` pool is never bound**, so `copy_a.chan` has no pool to draw
>    from. Added `bind channels *;`.
> 3. **The pool holds one channel** (the default size), but two parallel copies each
>    `lock` one. That can't be scheduled. Changed it to
>    `pool [2] channel_r channels;`.
>
> **Check this:** I assumed you have at least two DMA channels and want the copies to
> overlap. If there is only one, keep the pool at size 1 and replace `parallel` with a
> sequence.

pssparser reports only the first problem. The other two appear when a tool runs the
scenario, or when an agent knows the rules. The corrected file:

```{literalinclude} examples/review/burst-fixed.pss
:language: pss
:emphasize-lines: 1, 5, 6
```

## More prompts to try

These have not been run for this page:

> Which PSS construct fits a DMA engine with four channels shared by eight clients?

> Add coverage for every combination of prescale value and interrupt enable.
