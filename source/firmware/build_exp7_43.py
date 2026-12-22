# Experimental exp7-on-43 generator. Hardware behavior remains to be tested.
"""Build the exp7 frame-counter watchdog on LENOVO FIRMWARE 43 (not 44).

This is a port of exp7's watchdog to firmware 43. The repo's stock exp7 is a
patch of firmware 44, and the updater refuses any chip that does not hold 44
or a patch of 44 (protocol.c fix14), so a 43 chip is not supported out of the
box. This generator builds the same watchdog directly on top of firmware 43.

Watchdog (identical to exp7): hooks the timer-0 ISR and restarts the chip via
the bootloader's F455 reset routine when the host stops sending USB frames for
~0.4 s. This is the mechanism that fixes the "keyboard dead after restart"
bug, because the chip restarts itself while the host is quiet instead of getting
stuck.

Verified dependencies of firmware 43 (compared against firmware 44):
  * ISR hook at 0x330A == 75 d0 10 (MOV PSW,#10h) : identical
  * tick area at 0x8A10 free (0xFF)               : identical
  * XDATA vars 0xFF8-0xFFB                        : identical layout
  * bootloader F455 / F12C                        : byte-identical to 44
  * checksum convention sum(0x400..0xD800) & 0xFFFF: identical

Note: the exp4 idle-sleep redirect (4C7B in 44) is intentionally NOT ported here,
because its target offset differs in 43 and has 4 candidate locations. The
watchdog alone is the essential mechanism; if the watchdog-only patch is not
sufficient on hardware, the exp4 redirect can be added after locating 43's
sleep-entry.
"""
import hashlib, json, sys

from pathlib import Path

FW43_SHA = '6c674ecf0c0a617a2889bdad321f1b720ffff8011e9edea57133cd886f5f34f0'
UPPER_SHA = '6160ed916d5356c631a5e7939a55d3dae0b863199e0f33ba7e6680fe6f684d2a'
F455_BYTES = bytes.fromhex('7f057e0012f12c902f507408f07fe87e0312f12c901058e04440f0538e3f75d80280fe')
F12C_BYTES = bytes.fromhex('e4fdfcc3ed9fec9e5013e4fbe490200bf00bebb442f60dbd00010c80e622')

ISR_HOOK = 0x330A                       # timer-0 ISR: MOV PSW,#10h
ISR_ORIG = bytes.fromhex('75d010')
TICK = 0x8A10                           # free area for the watchdog
FRAME_LO = 0x2F56                       # hardware USB frame number, low byte
VAR_LAST = 0x0FF8                       # byte: last frame low byte seen
VAR_ARM = 0x0FF9                        # byte: frame changes seen, capped at ARM_CHANGES
VAR_STALL = 0x0FFA                      # word, big-endian: ticks without a frame change while armed
ARM_CHANGES = 16
STALL_TICKS = 0x0400
assert STALL_TICKS & 0xFF == 0

# Reuse exp7's watchdog code verbatim (it is base-image independent).
import build_exp7 as E7


def program():
    return E7.program()


def checksum(img):
    work = bytearray(img)
    work[0x7FFE] = work[0x7FFF] = 0xFF
    return sum(work[0x400:0xD800]) & 0xFFFF


def build(stock, upper):
    assert hashlib.sha256(stock).hexdigest() == FW43_SHA, 'Wrong firmware 43 image'
    assert len(upper) == 0x2800 and hashlib.sha256(upper).hexdigest() == UPPER_SHA, 'Wrong bootloader dump'
    assert upper[0xF455 - 0xD800:0xF455 - 0xD800 + len(F455_BYTES)] == F455_BYTES, 'F455 reset routine differs'
    assert upper[0xF12C - 0xD800:0xF12C - 0xD800 + len(F12C_BYTES)] == F12C_BYTES, 'F12C reset routine differs'
    img = bytearray(stock)
    assert img[ISR_HOOK:ISR_HOOK + 3] == ISR_ORIG, 'ISR hook bytes differ'
    code = program().build()
    assert all(b == 0xFF for b in img[TICK:TICK + len(code)]), 'tick area not free'
    img[ISR_HOOK:ISR_HOOK + 3] = bytes([0x12, TICK >> 8, TICK & 0xFF])   # LCALL tick
    img[TICK:TICK + len(code)] = code
    s = checksum(img)
    img[0x7FFE], img[0x7FFF] = s >> 8, s & 0xFF
    return bytes(img), s


if __name__ == '__main__':
    if len(sys.argv) == 3:
        # Preferred form: the read-only dump tool's single 64-KiB file
        # (logs/flash-dump-FULL-*.bin). Split it here instead of making the
        # user split it by hand: first 0xD800 bytes = app (stock-43 image),
        # rest = bootloader dump.
        dump = Path(sys.argv[1]).read_bytes()
        if len(dump) != 0x10000:
            raise SystemExit(f'Expected the full 64-KiB dump (65536 bytes), got {len(dump)}')
        stock, upper = dump[:0xD800], dump[0xD800:]
        out = Path(sys.argv[2])
    elif len(sys.argv) == 4:
        # Split form, kept for callers that already split the dump.
        stock = Path(sys.argv[1]).read_bytes()
        upper = Path(sys.argv[2]).read_bytes()
        out = Path(sys.argv[3])
    else:
        raise SystemExit('Usage: build_exp7_43.py FLASH_DUMP_FULL.BIN OUTPUT_BIN\n'
                         '   or: build_exp7_43.py STOCK_43_BIN UPPER_DUMP OUTPUT_BIN')
    image, s = build(stock, upper)
    with out.open('xb') as f:
        f.write(image)
    manifest = {
        'experiment': 'exp7-frame-counter-watchdog-on-fw43',
        'image_sha256': hashlib.sha256(image).hexdigest(),
        'base_firmware43_sha256': FW43_SHA, 'upper_dump_sha256': UPPER_SHA,
        'checksum': '%04X' % s, 'bytes': len(image),
        'tick_code_bytes': len(program().build()),
        'arm_changes': ARM_CHANGES, 'stall_ticks': STALL_TICKS,
        'diffs': [{'offset': hex(i), 'before': a, 'after': b}
                  for i, (a, b) in enumerate(zip(stock, image)) if a != b],
        'hardware_validated': False,
        'limits': [
            'Watchdog only: the exp4 idle-sleep redirect is NOT included (its offset differs in 43).',
            'Restarts whenever the host stops sending frames for ~0.4 s after it had been sending them: '
            'shutdown, restart, sleep, selective suspend. Keyboard wake from sleep is lost (as with exp4).',
            'XDATA vars 0xFF8-0xFFB assumed free (zeroed at boot), as with firmware 44; not independently verified for 43.',
            'Tick period inferred from stock suspend timing, not measured.',
            'Cannot act if the CPU is halted or interrupts are permanently disabled.',
        ],
    }
    out.with_suffix('.manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf8')
    print(json.dumps(manifest, indent=2))
