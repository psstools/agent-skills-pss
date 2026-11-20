# Worked example: WB DMA register tests

The model is the WB DMA operation model of `pssc`'s `examples/op_model/`:
`pss/` holds the device (`wb_dma_c`, eight `wb_dma_ch_c` channels, the
register package), `tests/` holds the pssunit suite and `tests/model.f`, the
device sources in dependency order. Every command below runs from `tests/`;
the outputs are real (pssc 0.3.0, `--seed 1`), with long register decodes
cut where marked `...`. Each run also writes a CTRF report,
`pssunit-ctrf.json`, unless given `--no-ctrf`.

```
tests/
  model.f              # target_cfg.pss + ../pss/*.pss, in order
  target_cfg.pss       # target_cfg_pkg: no event wait on the fake
  wb_dma_fx_c.pss      # the fixture
  regmap_a.pss         # register-map tests (this example)
  completion_a.pss ... # behaviour tests
```

## 1. The fixture

One component every test runs under. It owns the device and binds it, in a
`setup` function, at the address the fake platform hands out for `"dma"`.
Each test gets a freshly built tree, so nothing leaks between tests.

```pss
import pssunit_pkg::*;
import wb_dma_types_pkg::*;

component wb_dma_fx_c : fixture_c {
    wb_dma_c dma;

    @pssunit_pkg::setup
    function void bind_dma() {
        dma.initialize(base("dma"));
    }
}
```

## 2. A register test

The fake lays registers out from the model itself, so a wrong offset or a
field at the wrong bits is invisible to every behavioural test. These tests pin
the register map to the datasheet. Tests are `@pssunit_pkg::test` functions in
an `extend component` of the fixture; registers are named by their path from
the fixture, as string literals.

```pss
import pssunit_pkg::*;
import wb_dma_types_pkg::*;

extend component wb_dma_fx_c {
    @pssunit_pkg::test
    function void t_device_offsets() {
        check_eq(dma.regs.get_offset_of_instance("csr"), 0x0, "CSR at 0x0");
        check_eq(dma.regs.get_offset_of_instance("int_msk_a"), 0x4, "INT_MSK_A at 0x4");
        check_eq(dma.regs.get_offset_of_instance_array("bank", 0), 0x20, "channel 0 bank at 0x20");
        check_eq(dma.regs.get_offset_of_instance_array("bank", 3), 0x80, "channel 3 bank at 0x80");
    }

    @pssunit_pkg::test
    function void t_csr_status_bits() {
        // CHn_CSR.DONE is bit 11, ERR bit 12: set them as raw bits.
        poke_reg("dma.ch[3].regs.csr", 0x800);
        check_field("dma.ch[3].regs.csr", "done", 1, "bit 11 is DONE");
        check_field("dma.ch[3].regs.csr", "err", 0, "bit 12 is not DONE");
        poke_reg("dma.ch[3].regs.csr", 0x1000);
        check_field("dma.ch[3].regs.csr", "err", 1, "bit 12 is ERR");
    }
}
```

```
$ pssc test @model.f . --platform fake --seed 1 -k 't_device_offsets'
wb_dma_fx_c
  t_device_offsets ............................ PASS    0.00s  7/7 checks
wb_dma_routed_fx_c
  t_device_offsets ............................ PASS    0.00s  7/7 checks

2 passed    seed 1    0.00s
```

`wb_dma_routed_fx_c` derives from `wb_dma_fx_c`, so it inherits and re-runs
every test of its base: one test source, two test IDs.

## 3. Failing, then fixed

A new test for CHn_CSR.PRIO. The writer misread the datasheet and expects
the field at `[14:12]`:

```pss
extend component wb_dma_fx_c {
    @pssunit_pkg::test
    function void t_csr_prio_bits() {
        dma.ch[3].regs.csr.write_field("prio", 5);
        check_reg("dma.ch[3].regs.csr", 0x5000, "PRIO at [14:12]");
    }
}
```

Run it, recording a trace for each failing test:

```
$ pssc test @model.f . --platform fake --seed 1 --trace fail
wb_dma_fx_c
  ...
  t_csr_prio_bits ............................. FAIL    0.00s  0/1 checks
  ...

FAIL wb_dma_fx_c::t_csr_prio_bits
  1 of 1 check(s) failed
  FAIL regmap_a.pss:24:9  wb_dma_fx_c::t_csr_prio_bits  seed=1
    PRIO at [14:12]
    check_reg("dma.ch[3].regs.csr", 0x5000, "PRIO at [14:12]")
                                    │
                                    20480 (0x5000)
    dma.ch[3].regs.csr = 0x0000a000 {ch_en=0, dst_sel=0, ..., err=0, prio=5, rest_en=0, ...}
    last bus activity (2 of 2):
      #1   R32 0x1000_0080  dma.ch[3].regs.csr = 0x00000000 {ch_en=0, ..., prio=0, ...}   regmap_a.pss:23:9
      #2   W32 0x1000_0080  dma.ch[3].regs.csr = 0x0000a000 {ch_en=0, ..., prio=5, ...}   regmap_a.pss:23:9
  trace: .pssunit/traces/wb_dma_fx_c.t_csr_prio_bits.ndjson
  replay: pssc test @model.f . wb_dma_fx_c::t_csr_prio_bits --platform fake --seed 1

FAIL wb_dma_routed_fx_c::t_csr_prio_bits
  ...

19 passed, 2 failed    seed 1    0.07s
$ echo $?
1
```

Reading the card, top to bottom:

- `regmap_a.pss:24:9` -- the failing check; `seed=1` -- the seed to repeat it.
- `PRIO at [14:12]` -- the check's `what` string.
- The call, with each operand's value under it: the test expected `0x5000`.
- The register decoded into fields, read through the back door:
  `0x0000a000`, `prio=5`. The model wrote the value the test asked for;
  `0xa000` is `5 << 13`, i.e. PRIO is at `[15:13]`.
- The last bus accesses, each with the statement that made them: one
  read-modify-write by `write_field` at line 23, nothing else.
- `trace:` the recorded events; `replay:` the exact command for this test alone.

Same question, answered from the trace instead of by reading the card:

```
$ pssc trace why .pssunit/traces/wb_dma_fx_c.t_csr_prio_bits.ndjson 'dma.ch[3].regs.csr.prio'
dma.ch[3].regs.csr.prio = 5: written 40960 at event 67, regmap_a.pss:23
  by regmap_a.pss:23  | dma.ch[3].regs.csr.write_field("prio", 5);
    c:dma.ch[3].regs.$handle: set at ../pss/wb_dma_ch_c.pss:123  | regs.set_handle(bank);
      l:bank: operation input (call initialize$call27 args [3, 268435584])
```

The value came straight from the test's own `write_field`; the model's field
layout is the datasheet's (`[15:13]`). The test is wrong, not the model. Fix the
expectation (`0xa000, "PRIO at [15:13]"`) and rerun only what failed:

```
$ pssc test @model.f . --platform fake --seed 1 --lf --trace all
wb_dma_fx_c
  t_csr_prio_bits ............................. PASS    0.00s  1/1 checks
wb_dma_routed_fx_c
  t_csr_prio_bits ............................. PASS    0.00s  1/1 checks

2 passed    seed 1    0.01s
```

Comparing the failing run's trace with the passing one confirms the device
saw exactly the same bus traffic -- only the expectation changed:

```
$ cp .pssunit/traces/wb_dma_fx_c.t_csr_prio_bits.ndjson /tmp/failing.ndjson   # before the fix
$ pssc trace diff /tmp/failing.ndjson .pssunit/traces/wb_dma_fx_c.t_csr_prio_bits.ndjson
same: 2 steps (accesses and imports)
```

Had the model been at fault, `trace diff` would name the first access that
differs (and exit 1), and the fix would go in `../pss/`, not in the test.

## 4. The same failure as JSON

With `--json`, `pssc test` prints `pssunit.events/1` NDJSON. The failing test's
`test.end` event carries the card (`message`), structured `failures`, and the
`repro` command:

```
$ pssc test @model.f . --platform fake --seed 1 --json -k t_csr_prio_bits --fixture wb_dma_fx_c
{"event":"run.start","schema":"pssunit.events/1","tests":1,"seed":1}
{"event":"test.start","id":"wb_dma_fx_c::t_csr_prio_bits","name":"t_csr_prio_bits","suite":"wb_dma_fx_c","file":"regmap_a.pss","line":21}
{"event":"test.end","id":"wb_dma_fx_c::t_csr_prio_bits","status":"fail","duration_ms":2,"seed":1,"message":"1 of 1 check(s) failed\nFAIL regmap_a.pss:24:9 ...","failures":[{"file":"regmap_a.pss","line":24,"col":9,"kind":"check_reg","message":"PRIO at [14:12]"}],"checks":{"passed":0,"failed":1,"skipped":0},"repro":"pssc test @model.f . wb_dma_fx_c::t_csr_prio_bits --platform fake --seed 1"}
{"event":"run.end","summary":{"passed":0,"failed":1,"error":0,"skipped":0,"xfailed":0,"xpassed":0},"exit":1,"duration_ms":79}
```

## 5. Stepping to the write in the debugger

The same question once more, live: stop when PRIO is written.

```
$ pssc dbg start @model.f . wb_dma_fx_c::t_csr_prio_bits --platform fake --seed 1 --json
{"event": "stopped", "reason": "entry", "schema": "pssunit.stop/1", "seed": 1, "session": "1", "test": "wb_dma_fx_c::t_csr_prio_bits"}
$ pssc dbg watch 'dma.ch[3].regs.csr.prio' --json
{"session": "1", "watch": {"field": "prio", "id": 1, "rw": "w", "verified": false, ...}}
$ pssc dbg continue --json
{"event": "stopped", "reason": "watch", "source": {"file": "regmap_a.pss", "line": 23, "col": 9},
 "detail": {"rw": "w", "addr": 268435584, "data": 40960, "width": 32},
 "watches": [{"id": 1, "path": "dma.ch[3].regs.csr.prio", "value": 5, ...}], ...}
$ pssc dbg end --json
{"ended": true, "session": "1"}
$ pssc daemon stop
```

(JSON reformatted onto one line each; `pssc dbg` pretty-prints it.)
