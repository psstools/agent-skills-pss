# Interval timer

A 32-bit down-counter on a 32-bit bus. One interrupt output, `irq`.

## Registers

| Offset | Name   | Access | Reset | Description                 |
|--------|--------|--------|-------|-----------------------------|
| 0x00   | CTRL   | RW     | 0     | Control                     |
| 0x04   | LOAD   | RW     | 0     | Start value, in clock ticks |
| 0x08   | COUNT  | RO     | 0     | Current value               |
| 0x0C   | STATUS | W1C    | 0     | Events                      |

CTRL: bit 0 `EN`, bit 1 `IRQ_EN`, bits 5:4 `PRESCALE` (0: /1, 1: /4, 2: /16,
3: /64). Other bits are reserved and read as 0.

STATUS: bit 0 `EXPIRED`. Write 1 to clear it. Other bits are reserved.

## Operation

Writing 1 to `EN` copies LOAD to COUNT and starts counting. When COUNT reaches 0
the timer sets `EXPIRED`, clears `EN` and stops. `irq` is high while both
`EXPIRED` and `IRQ_EN` are 1. Writing 0 to `EN` stops the timer early and does
not set `EXPIRED`. Writes to LOAD while `EN` is 1 are ignored.
