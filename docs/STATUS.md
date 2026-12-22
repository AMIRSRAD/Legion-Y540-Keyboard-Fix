# Test status

**Current state (3 Nov):** **exp7** (frame-counter watchdog) is the recommended fix. On the author's laptop it works through repeated shutdowns and restarts, and the backlight flashes ~0.5 s after power-off each time. It is under longer-term test (exp4 also looked perfect at first and failed days later). exp8 alone did not fix it; exp9 (exp7 + exp8) is an untested spare.

## Author's laptop

Lenovo Legion Y540-15IRH (81SX), BIOS BHCN35WW, Windows 11 26200.

| Date (2026) | Firmware | Test | Result |
|---|---|---|---|
| 13 Oct | exp3 | ordinary restarts | initially seemed better, then failed again |
| 16 Oct | exp3 | ordinary restart, boot trace | **failed** — keyboard silent, no self-recovery ([trace findings](boot-trace-1-findings.md)) |
| 16 Oct | exp4 install, attempt 1 | — | write stopped part-way (bootloader stopped answering); no damage |
| 16 Oct | exp4 install, attempt 2 | — | written and verified |
| 16 Oct | exp4 | ordinary shutdown, boot trace | **works** — keyboard enumerates on first attempt |
| 16 Oct | exp4 | Shift + shutdown, boot trace | **works** — keyboard enumerates on first attempt |
| 16 Oct | exp4 | several further shutdowns / Shift+shutdowns | **works**; backlight flashes once at power-off |
| about 2 days later | exp4 | ordinary shutdown | **failed once** — no backlight flash at power-off; reinstall on 2 Nov showed the chip still held exactly exp4, so exp4's reset simply did not fire that time |
| 2 Nov | exp5 (exp4 + idle-gate vetoes removed) | install | **withdrawn** — keyboard restarted every 1.6 s and could not be reached from Windows; the removed hardware check (`16E0`) is the chip's real "bus suspended" signal |
| 2 Nov | exp4 restored | Linux live-USB rescue ([tools/linux-rescue](../tools/linux-rescue/)) | **recovered**, keyboard working again |
| 2 Nov | exp6 (exp4 without activity vetoes) | normal shutdown | **failed** — no flash, dead in Windows |
| 2 Nov | exp4/exp6 | read-only probe | found the USB frame counter (2F55:2F56) |
| 3 Nov | exp8 (stock + bus-reset fix) | restarts / shutdowns | **failed** — backlight stays on through shutdown, dead in Windows |
| 3 Nov | **exp7** (exp4 + frame-counter watchdog) | repeated restarts and shutdowns | **works** — flash ~0.5 s after power-off, keyboard fine in Windows; long-term test ongoing |

## Other laptops

| Model | BIOS | Firmware | Result | Report |
|---|---|---|---|---|
| Y540-15IRH (81SX) | BHCN45WW | exp7 | **works** — restart, shutdown, sleep | [#1](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/1) |
| **Y540-17IRH (81Q4)**, 17-inch | BHCN45WW, EC 1.45 | exp7 | **works** (early) | [#4](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/4) |
| Y540 | — | exp7 | install stopped during the backup read (bootloader stall, code 31), nothing erased; fix14 updater now retries stalled reads | [#5](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/5) |
| Y540-17IRH (81Q4), firmware **43** | BHCN45WW | stock **43** → exp7 via UEFI (local build for this exact image) | keyboard types in Windows afterwards; Linux, cold boots, suspend/resume and restoring 43 **not verified**. Firmware 43 image SHA-256 (first 55,296 bytes) `6c674ecf0c0a617a2889bdad321f1b720ffff8011e9edea57133cd886f5f34f0`, identical to the Y545 REV_0043 dump. Single result; the updater still refuses firmware 43 | [#10](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/10) |
| Y540-15IRH (81SX) | BHCN45WW | exp7 from UEFI | keyboard dead after a failed Vantage update, even in BIOS; chip visible only after a power cut **with the battery disconnected**, booting on charger only; then **fixed** (works in BIOS and Windows, survives restart and shutdown) | [#11](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/11) |
| Y540-15IRH (81SX), firmware **43** | BHCN45WW | exp7-43 (owner's own build, watchdog only) | owner reports it survives restarts, cold boots and suspend/resume; Linux untested; **not merged or enabled yet** | [PR #13](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/pull/13) |
| Y540 (Windows 10) | — | exp7 | **works** (first try needed a power cycle) | [#12](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/12) |
| Y545 (81Q6) | BHCN45WW | firmware **43** (`REV_0043`) | **not supported yet** — exp7 patches firmware 44, and the updater refuses other firmware. Dump obtained: same bootloader and same timer-interrupt code as 44, but 22,497 other bytes differ; a 43-specific build looks feasible, being investigated | [#3](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/3) |
| Y545 (second owner, BIOS BHCN45WW 24 May 2022) | BHCN45WW | firmware **44** (`REV_0044`) | dump byte-identical to the Y540's firmware 44 and bootloader; **exp7 fixes "dead when booting on the charger"** (works after shutdown, restart and Windows-update restart); longer-term test ongoing | [#3](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/3) |
| Y540-15IRH, BHCN45WW | BHCN45WW | stock 44 → exp7 **from UEFI** | keyboard dead even after full power removal; **works** after exp7 written with [tools/uefi-flash](../tools/uefi-flash/README.md) (two laptops) | [#7](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/7), [#6](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/6) |
| Y540-15IRH-PG0 | BHCN45WW | not firmware 44 | updater refused ("Firmware not 44"); then **fixed in hardware** by replacing the L23 choke with wire links — works perfectly; dump requested | [#8](https://github.com/AMIRSRAD/Legion-Y540-Keyboard-Fix/issues/8) |

Please open an issue with your model, BIOS version and result.
