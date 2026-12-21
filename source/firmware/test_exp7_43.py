"""Offline checks for the exp7-on-43 watchdog.

Reuses the 8051-model CPU and isr() from test_exp7.py (they are base-image
independent: they run the real timer-0 ISR with the frame watchdog hook and the
bootloader F455 bytes). Only the build and diff-check are 43-specific: the base
is firmware 43 (no exp4), so diffs are checked against stock 43.
"""
import hashlib, json, pathlib, sys

import build_exp7_43 as B
from test_exp7 import CPU, isr  # noqa: F401  (CPU used by isr; kept for parity)


def main(stock_path, upper_path):
    stock, upper = stock_path.read_bytes(), upper_path.read_bytes()
    image, s = B.build(stock, upper)
    code_len = len(B.program().build())
    allowed = set(range(0x330A, 0x330D)) | set(range(B.TICK, B.TICK + code_len)) | {0x7FFE, 0x7FFF}
    diffs = {i for i, (a, b) in enumerate(zip(stock, image)) if a != b}
    assert diffs <= allowed, sorted(map(hex, diffs - allowed))
    assert B.checksum(image) == s == (image[0x7FFE] << 8 | image[0x7FFF])
    full = image + upper
    ram = None

    def run(frame, bank=0):
        nonlocal ram
        cpu, out = isr(full, frame, ram, bank)
        ram = dict(cpu.xram)
        return cpu, out

    # 1. power-on with a static (garbage) frame value: one change, never arms, never resets
    ram = None
    for i in range(5000):
        cpu, out = run(0x77)
        assert out == 'reti'
    assert ram.get(B.VAR_ARM) == 1 and ram[0x00CF] == 1
    # 2. live bus: frame advances every ~2.6 ticks -> arms, stall counter keeps clearing
    frame = 0
    for i in range(20000):
        frame = (i * 100 // 260) & 0xFF
        cpu, out = run(frame, bank=i & 3)
        assert out == 'reti', i
        assert cpu.psw_bank == (i & 3), 'PSW restored'
        assert cpu.a == 0x5A, 'ACC restored'
    assert ram[B.VAR_ARM] == B.ARM_CHANGES
    assert ram.get(B.VAR_STALL, 0) == 0 and ram.get(B.VAR_STALL + 1, 0) <= 3
    # 3. bus reset (SE0, no frames) for 50 ms ~= 130 ticks: no reset, then frames resume
    for i in range(130):
        assert run(frame)[1] == 'reti'
    frame = (frame + 1) & 0xFF
    assert run(frame)[1] == 'reti' and ram[B.VAR_STALL] == ram[B.VAR_STALL + 1] == 0
    # 4. host stops (shutdown/handover): reset exactly at STALL_TICKS unchanged ticks
    n = 0
    while True:
        cpu, out = run(frame)
        n += 1
        if out == 'reset':
            break
        assert n < B.STALL_TICKS + 5
    assert n == B.STALL_TICKS, n
    assert not cpu.ea and cpu.psw_bank == 0
    assert cpu.run(until_pc=0xF476) == 'sentinel'
    assert cpu.xram[0x2F50] == 8 and cpu.sfr[0xD8] == 2
    # 5. after the watchdog reset, startup zeroes 0000-0FFF: host still off -> no second reset
    ram = {}
    for i in range(20000):
        assert run(frame)[1] == 'reti'
    # 6. fewer than ARM_CHANGES frame changes never arm
    ram = {}
    for k in range(B.ARM_CHANGES - 1):
        run(k + 1)
    for i in range(B.STALL_TICKS * 3):
        assert run(B.ARM_CHANGES - 1)[1] == 'reti'
    result = {'image_sha256': hashlib.sha256(image).hexdigest(), 'checksum': '%04X' % s,
              'changed_vs_43': sorted(hex(d) for d in diffs), 'tick_code_bytes': code_len,
              'reset_after_ticks': n, 'physical_reset_modeled': False}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: test_exp7_43.py STOCK_43_BIN UPPER_DUMP')
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
