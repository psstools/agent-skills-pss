---
name: pssunit
description: Write, run and debug pssunit unit tests for PSS models with `pssc test` -- test actions and
  functions in a fixture component, checks, platform doubles and mocks, expected access sequences --
  then close the loop with failure cards, `pssc trace why|slice|diff`, `pssc dbg`, coverage gaps
  (`pssc cov gaps|diff`) and mutation testing (`pssc test --mutate`). Use when asked to add, run, fix,
  triage or strengthen tests of a PSS operation or register model, or to find what the tests miss.
---

# pssunit: unit tests for PSS models

pssunit tests are PSS. A test is an action or a function in a **fixture
component**; `pssc test` compiles the model plus the tests, runs every test on a
fresh component tree against a platform (normally `--platform fake`, a register
fake), and reports each as a short **failure card** with a repro command. The
same test runs on the Python VM, the C engine or the generated code
(`--engine py|c|gen-py|gen-sv`).

Use this skill to:

- add tests for an operation or a register map;
- run a suite and read what failed;
- triage a failure to "the test is wrong" or "the model is wrong";
- find what the tests do not reach (coverage) or do not check (mutation).

Writing the model itself is other skills' job: `pss-operation-model-create`,
`pss-register-model-create`, `pss-language-ref`.

Files here:

- `reference/cli.md` -- every `pssc` command, argument and output schema,
  generated from `reference/pssc-help.json` (a snapshot of `pssc help --json`).
  On a live install, run `pssc help --json` yourself: one call describes the
  whole tool.
- `examples/wb-dma.md` -- a worked WB DMA suite: the fixture, register tests,
  a failing-then-fixed test with its card, the trace and debugger views.

## 1. The shape of a test

```pss
import pssunit_pkg::*;          // test_a, fixture_c, mock_c, the checks
import wb_dma_types_pkg::*;

// The fixture: the root every test runs under. Fresh for every test.
component wb_dma_fx_c : fixture_c {
    wb_dma_c dma;

    @pssunit_pkg::setup                    // before each test (also: teardown, session)
    function void bind_dma() { dma.initialize(base("dma")); }
}

extend component wb_dma_fx_c {
    // A function test: the cheapest kind.
    @pssunit_pkg::test
    function void t_csr_prio_bits() {
        dma.ch[3].regs.csr.write_field("prio", 5);
        check_reg("dma.ch[3].regs.csr", 0xa000, "PRIO at [15:13]");
    }

    // An action test: a concrete action derived from test_a.
    action sw_copy_a : test_a {
        exec body { comp.sw_copy(); }
    }
}
```

Rules that bite:

- Registers are named by their **path from the fixture, as a string literal**
  (`"dma.ch[0].regs.csr"`). Every string argument of a check or double call
  must be a literal: pssc rewrites these calls before lowering.
- The last argument of every check, `what`, is optional; always give it -- it is
  the card's headline.
- `@pssunit_pkg::property {.runs=N}` on an action test re-solves its `rand`
  attributes N times (failures are shrunk on the py engine and their seeds kept in
  `.pssunit/regressions/`). `@pssunit_pkg::expect_error {.text="..."}` passes only
  if the test stops with that error. `@pssunit_pkg::tag {.name="..."}` feeds `-m`.
- A fixture derived from another inherits and re-runs all its tests, under a new
  test ID (`derived_fx_c::t_x`).

### Checks (all continue on failure except `require` and `fail`)

| call | meaning |
|---|---|
| `check(e)` / `require(e)` | `e` holds; `require` stops the test |
| `check_eq(a, b)`, `check_ne`, `_lt`, `_le`, `_gt`, `_ge` | compare two `int[64]` |
| `check_reg(reg, v)` | register value (back door, no bus access) is `v` |
| `check_field(reg, field, v)` | one field of it is `v` |
| `check_written(reg, field, v)` | the test's last write set the field to `v` |
| `check_not_accessed(reg)` | the test never read or wrote the register |
| `fail(msg)` | fail and stop |

### Platform doubles (need a platform; `--platform fake` implements them)

| call | meaning |
|---|---|
| `base(name)` | base address of the named block (bind the device with it) |
| `poke_reg(reg, v)`, `poke_field(reg, field, v)` | set through the back door |
| `mem_poke(addr, data, size)`, `mem_peek(addr, size)` | memory, no bus access |
| `status_sequence(reg, field, v)` | queue `v` as the field's next read (script a poll) |
| `complete_after(reg, field, reads)` | clear the field after `reads` reads |
| `fail_on_access(reg)` | fail if the model touches it |

The fake has no DMA engine, so a polling driver needs its reads scripted:

```pss
// arming read-modify-write sees done=0; the next poll sees done=1
status_sequence("dma.ch[0].regs.csr", "done", 0);
status_sequence("dma.ch[0].regs.csr", "done", 1);
check(dma.ch[0].transfer_single(cfg) == WB_DMA_DONE, "transfer completes");
```

### Mocks: device behaviour in PSS

A component derived from `pssunit_pkg::mock_c`, added to the fixture, whose
`target function`s react to accesses. A typo in `.reg`/`.field` is an error at
the annotation.

```pss
component wb_dma_mock_c : pssunit_pkg::mock_c {
    @pssunit_pkg::on_write {.reg = "wb_dma_ch_regs_c.csr", .field = "ch_en"}
    target function void armed(pssunit_pkg::access_s a) {
        pssunit_pkg::schedule_after(2, "done", a.index);
    }
    @pssunit_pkg::on_event {.name = "done"}
    target function void finish(int ch) {
        pssunit_pkg::poke_field_at(ch, "wb_dma_ch_regs_c.csr", "done", 1);
        pssunit_pkg::raise_irq();
    }
}
extend component wb_dma_fx_c { wb_dma_mock_c mock; }
```

Virtual time advances only when every thread waits: a driver that polls with a
bare `yield` never lets `schedule_after` come due, so use `status_sequence` or
`complete_after` for it. Mock state lives in `state_get(key)`/`state_set(key, v)`.

### Expected access sequences (opt-in; prefer checking results)

Where the *order* is the point:

```pss
expect_write("dev.regs.ctl", "irq", 1);   // "" as field: whole-register value
expect_read("dev.regs.st");
dev.start();
check_seq("start, then poll");            // in order, others may interleave
// check_seq_strict(what): exactly these, in order
```

An `expect_` that no `check_seq` checks fails the test at its end.

## 2. Running

From the directory holding the tests and a filelist of the model:

```
pssc test @model.f . --platform fake --seed 1            # human report
pssc test @model.f . --platform fake --seed 1 --json     # NDJSON, schema pssunit.events/1
pssc test @model.f . --collect-only --json               # the catalog, pssunit.catalog/1
```

- `@model.f` is the model's sources in dependency order; `.` adds every `*.pss`
  here (the tests). A src-spec with `::` is a test-ID glob
  (`wb_dma_fx_c::t_csr_*`); `FILE:LINE` selects the tests spanning that line.
- Always pass `--seed N`: the default is random. `--seeds N` runs every test N
  times.
- Narrow with `-k EXPR`, `-m TAG`, `--fixture NAME`, `--group NAME`; `-x` stops at
  the first failure; `-j N` runs in parallel with identical results.
- `--strict` fails a test that recorded no checks. Use it for new tests.
- Every run writes `pssunit-ctrf.json` unless `--no-ctrf` (or `--ctrf PATH`).
- Before running, the code under test must pass the op-model gate (`--targets`,
  default op-model-c); `--targets none` skips it.

Exit codes (`pssc test`): `0` all passed · `1` a test failed (a report exists) ·
`2` the model did not compile / gate refused (no report) · `3` internal error or
the platform did not load · `5` nothing selected (a stale filter: not a pass).

Statuses: `PASS`, `FAIL` (ran and said something untrue), `ERROR` (never got
far enough: solver or runtime failure), `SKIP`, `XFAIL`, `XPASS` (a failure:
stale `.xfail`).

### Reading a failure card

```
FAIL regmap_a.pss:24:9  wb_dma_fx_c::t_csr_prio_bits  seed=1      <- where, test ID, seed
  PRIO at [14:12]                                                 <- the check's `what`
  check_reg("dma.ch[3].regs.csr", 0x5000, "PRIO at [14:12]")      <- the call ...
                                  │
                                  20480 (0x5000)                  <- ... each operand's value
  dma.ch[3].regs.csr = 0x0000a000 {..., prio=5, ...}              <- the register, decoded
  last bus activity (2 of 2):                                     <- accesses + source lines
    #1   R32 0x1000_0080  dma.ch[3].regs.csr = 0x00000000 {...}   regmap_a.pss:23:9
    #2   W32 0x1000_0080  dma.ch[3].regs.csr = 0x0000a000 {...}   regmap_a.pss:23:9
trace: .pssunit/traces/wb_dma_fx_c.t_csr_prio_bits.ndjson         <- with --trace fail|all
replay: pssc test @model.f . wb_dma_fx_c::t_csr_prio_bits --platform fake --seed 1
```

Decide from the card first: compare the operands with the decoded register and
the accesses. If the model did what the test asked and the expectation is
wrong, fix the test; if the accesses are wrong, fix the model. In `--json`, the
`test.end` event of a failed test has `failures[]` (`file`, `line`, `col`,
`kind`, `message`), the card in `message` and the command in `repro`.

### Rerunning

- `pssc test @model.f . --platform fake --seed 1 --lf` -- only last run's failures
  (`.pssunit/lastfailed`; all tests if none failed).
- `pssc test @model.f . --platform fake --seed 1 --changed` -- skip tests that last
  passed with the same slice (their source and everything they reach), options and
  seed. The first `--changed` run writes the record (`.pssunit/results.json`) and
  runs everything. `--changed --base REV` compares with a git revision instead.
- `--watch` reruns `--changed` on every save.

## 3. Debugging

Traces (record with `pssc test ... --trace fail` or `--trace all`):

```
pssc trace why   TRACE 'dma.ch[3].regs.csr.prio'   # where its value came from, back to op inputs
pssc trace slice TRACE --reg 'dma.ch[3].regs.csr'  # every access to it, with the statement
pssc trace diff  A B                               # first differing access/import (exit 1 if any)
pssc trace show  TRACE
```

Register paths are as the trace names them -- from the fixture (`dma.ch[3]...`);
the error message lists the registers the trace has. All take `--json`.

Interactive (`pssc dbg`, a session kept in the workspace daemon; each command
blocks until the next stop and prints one stop record):

```
pssc dbg start @model.f . wb_dma_fx_c::t_csr_prio_bits --platform fake --seed 1 --json
pssc dbg watch 'dma.ch[3].regs.csr.prio' --json      # --rw, --value N
pssc dbg break add regmap_a.pss:23 --json
pssc dbg continue --json                             # also: step, next, out, back, rc
pssc dbg bt; pssc dbg locals; pssc dbg regs; pssc dbg bus; pssc dbg eval 'EXPR'
pssc dbg end; pssc daemon stop
```

`pssc model explain ADDR|PATH` tells which register an address is and which
operations touch it.

## 4. Loops to close

Each loop is a short transcript; every step's output names the next step's input.

### Test to coverage

```
$ pssc test @model.f . --platform fake --seed 1 -q --cov cov.json
21 passed    seed 1    0.13s
$ pssc cov gaps cov.json --kind statement            # --json: schema pssc.cov-gaps/1
../pss/wb_dma_ch_c/functions/set_auto_restart.pss:34: statement never run (wb_dma_ch_c::set_auto_restart/1)
      32 |         }
      33 |
  >   34 |         regs.csr.write_field("ars", enable);
      35 |     }
...
```

Write a test that reaches the gap and checks what it does (not merely calls it):

```pss
extend component wb_dma_fx_c {
    @pssunit_pkg::test
    function void t_set_auto_restart() {
        dma.ch[0].set_auto_restart(1);
        check_written("dma.ch[0].regs.csr", "ars", 1, "ARS written");
        check_reg("dma.ch[0].regs.csr", 0x40, "only ARS set");
        check_not_accessed("dma.ch[1].regs.csr", "other channels untouched");
    }
}
```

```
$ pssc test @model.f . --platform fake --seed 1 --changed --cov cov2.json
23 passed    seed 1    0.18s
$ pssc cov gaps cov2.json --kind statement | grep set_auto_restart.pss
../pss/wb_dma_ch_c/functions/set_auto_restart.pss:31: statement never run (wb_dma_ch_c::set_auto_restart/0/then/0)
```

Keep the test only if it passes **and** a gap closed (line 34 is gone; line 31
is the no-ARS branch, unreachable on this configuration). For a change under
review, `pssc cov diff cov.json --base origin/main` lists only the gaps on lines
changed since that revision. If the test fails, find out first whether the
test's belief or the model is wrong (next loop) -- never weaken the check to
make it pass.

### Triage

```
failure card                       -> what was expected, what the register holds
pssc trace why TRACE 'REG.FIELD'   -> which statement wrote it, from which inputs
fix the test or the model
pssc test @model.f . --platform fake --seed 1 --lf --trace all
pssc trace diff FAILING.ndjson .pssunit/traces/ID.ndjson   -> what changed on the bus
```

`trace diff` saying `same:` means the model's bus traffic did not change: the
fix was to the expectation. Copy the failing trace aside before rerunning --
the rerun overwrites `.pssunit/traces/`. The full walk-through, with outputs, is
`examples/wb-dma.md`.

### Mutation testing

Coverage says what ran; mutation says what was *checked*. After a green run,
`--mutate` runs each mutant of the model (flipped operator, constant off by one,
moved offset, swapped field) against the tests that reach it, and exits 1 if any
survive:

```
$ pssc test @model.f . --platform fake --seed 1 -q --mutate --mutate-kinds offset,field --mutate-max 20
21 passed    seed 1    0.08s
NOT COVERED: ../pss/wb_dma_c/functions/write_descriptor.pss:46:37 field 'inc_dst' -> 'src_sel'
SURVIVED: ../pss/wb_dma_ch_c/functions/configure_channel.pss:41:13 field 'src_sel' -> 'dst_sel'
SURVIVED: ../pss/wb_dma_ch_c/functions/configure_channel.pss:43:32 field 'inc_src' -> 'mode'
...
mutation score 18.8%: 3 killed, 13 survived, 2 not covered, 2 invalid (did not compile) of 20
```

`SURVIVED` = a test ran that code but no check noticed the change: add a check
that tells the two apart. Here every test leaves most cfg fields 0, so writing
`src_sel` into `dst_sel` goes unseen; give each field a distinct value and check
every CSR bit:

```pss
extend component wb_dma_fx_c {
    @pssunit_pkg::test
    function void t_configure_channel_csr() {
        wb_dma_ch_cfg_s cfg;
        cfg.tot_sz = 16;
        cfg.src_if = WB_DMA_IF1;
        cfg.dst_if = WB_DMA_IF0;
        cfg.inc_src = 1;
        cfg.inc_dst = 0;
        cfg.mode = WB_DMA_SOFTWARE;
        cfg.int_on_chunk = 1;
        dma.ch[0].configure_channel(cfg);
        check_field("dma.ch[0].regs.csr", "src_sel", 1, "SRC_SEL");
        check_field("dma.ch[0].regs.csr", "dst_sel", 0, "DST_SEL");
        check_field("dma.ch[0].regs.csr", "inc_src", 1, "INC_SRC");
        check_field("dma.ch[0].regs.csr", "inc_dst", 0, "INC_DST");
        check_field("dma.ch[0].regs.csr", "mode", 0, "MODE");
        check_field("dma.ch[0].regs.csr", "ine_chk_done", 1, "INE_CHK_DONE");
        check_field("dma.ch[0].regs.csr", "int_err", 0, "INT_ERR");
        check_field("dma.ch[0].regs.csr", "ch_en", 0, "not armed");
    }
}
```

`NOT COVERED` = no test reaches it: the coverage loop. Rerun with the **same**
`--seed` and `--mutate-max` to get the same sample, and compare the score -- no
`configure_channel` mutant survives now:

```
$ pssc test @model.f . --platform fake --seed 1 -q --mutate --mutate-kinds offset,field --mutate-max 20
23 passed    seed 1    0.06s
...
mutation score 56.2%: 9 killed, 7 survived, 2 not covered, 2 invalid (did not compile) of 20
```

Kinds: `operator`, `constant`, `offset`, `field`. `-j N` runs N mutants at once.
Start with a small `--mutate-max`; a full run is one test run per mutant.

## 5. Checklist for a new test

- [ ] In an `extend component` of the fixture (or a new fixture deriving `fixture_c`).
- [ ] Every check has a `what`; registers named by literal path from the fixture.
- [ ] Checks results (`check_reg`, `check_field`, `check_written`), not just
      "it returned"; order only via `expect_*`/`check_seq` where order matters.
- [ ] Passes with `--strict` and a fixed `--seed`; fails when the behaviour it
      pins is broken (try it: break the expectation once, read the card).
- [ ] Closes a gap in `pssc cov gaps` or kills a surviving mutant.
