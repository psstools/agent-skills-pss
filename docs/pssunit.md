# pssunit

Writes unit tests for a PSS model, runs them and works through the failures. The
tests are PSS too. They run with `pssc test` against a simulated register map, so
they need no simulator and no hardware. The skill also covers debugging a failed
test, finding code no test reaches, and changing the model on purpose to see whether
a test notices (mutation testing).

It needs [pssc](https://psstools.github.io/pssc/): `pip install pssc`.

## Example

> Use the pssunit skill. Write unit tests for the timer's operations and run them.

The simulated registers only store values, so the agent first wrote a stand-in for
the timer that counts down, sets `EXPIRED` and raises the interrupt. Then it wrote
ten tests. The setup and the first test:

```{literalinclude} examples/timer/tests/timer_tests.pss
:language: pss
:caption: tests/timer_tests.pss (start)
:lines: 1-60
```

Running them from the folder that holds `src` and `tests`:

```console
$ pssc test @tests/model.f tests/timer_tests.pss --platform fake --seed 1 \
    --strict --targets op-model-sv --no-ctrf
timer_fx_c
  t_stop_wakes_waiter_a ....................... PASS    0.00s  1/1 checks
  t_count_action_a ............................ PASS    0.01s  8/8 checks  8 runs
  t_register_offsets .......................... PASS    0.00s  3/3 checks
  t_start_programs_the_timer .................. PASS    0.00s  3/3 checks
  t_start_clears_stale_expired ................ PASS    0.00s  1/1 checks
  t_check_pending_while_running ............... PASS    0.00s  1/1 checks
  t_check_expired_is_repeatable ............... PASS    0.00s  3/3 checks
  t_stop_disables_without_expiry .............. PASS    0.00s  3/3 checks
  t_expiry_clear .............................. PASS    0.00s  2/2 checks
  t_count_waits_for_expiry .................... PASS    0.00s  3/3 checks

10 passed    seed 1    0.02s
```

`tests/model.f` lists the model's files in order. `--targets op-model-sv` says the
model is meant for SystemVerilog: without it, pssc also requires that the model can
become C, and an operation that blocks cannot.

The agent's reply included the limits of its own tests:

> The expiry behaviour comes from my mock of the spec, not from RTL. The tests
> deliver `irq` to `notify_irq()` through the test platform, so they do not show that
> your environment will.

## More prompts to try

These have not been run for this page:

> Test `t_expiry_clear` fails. Is the test wrong, or the model?

> What do the timer's tests not cover?

To write tests yourself, see
[Writing tests](https://psstools.github.io/pssc/writing-tests.html) in the pssc
documentation.
