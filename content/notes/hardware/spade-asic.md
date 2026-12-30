---
date: 2026-10-18
---

# spade to silicon

I've been having a blast tinkering with [Spade](https://spade-lang.org), a hardware language that
compiles to Verilog.

Check out the [code](https://github.com/Serikuly-Miras/logic) and the designs:

- [add16](https://github.com/Serikuly-Miras/logic/blob/main/src/add16.spade) — 16-bit ripple-carry adder
- [mul16](https://github.com/Serikuly-Miras/logic/blob/main/src/mul16.spade) — 16×16 combinational multiplier
- [blinky](https://github.com/Serikuly-Miras/logic/blob/main/src/blinky.spade) — counter that toggles an LED
- [fifo16](https://github.com/Serikuly-Miras/logic/blob/main/src/fifo16.spade) — 16-entry synchronous FIFO
- [t21](https://github.com/Serikuly-Miras/logic/blob/main/src/tis100.spade) — tis100's basic execution node, a tiny processor
