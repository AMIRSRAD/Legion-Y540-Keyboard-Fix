"""Generate fw_images.h for the firmware-43 local build.

Embeds the exp7-43 image (the fix, built on the firmware-43 base) as FW_EXP7 and
the original Lenovo firmware 44 as FW_STOCK44 (restore target). SHA-256 of both
images is verified before embedding, so a wrong image is never flashed.

The exp7-43 image is NOT shipped in the repo (binaries are gitignored): build it
first with source/firmware/build_exp7_43.py from your own firmware-43 dump:

  python3 source/firmware/build_exp7_43.py FLASH_DUMP_FULL.BIN 43-reset-exp7.bin

where FLASH_DUMP_FULL.BIN is the single 65,536-byte file (logs/flash-dump-FULL-*.bin)
that the read-only dump tool (download/Y540-Firmware-Dump.zip) writes; the builder
splits it itself into the 55,296-byte application region and the 10,240-byte
bootloader dump. (The older split form is still accepted:
build_exp7_43.py STOCK_43.BIN UPPER_DUMP.BIN OUTPUT_BIN.) The builder asserts the
stock-43 SHA-256 (6c674ecf..., the image reported in issues #3 and #10) and the
bootloader reset-routine bytes, so a mismatching chip fails safe.

The fw44 restore image is read from the tracked download/Y540-Keyboard-Fix.zip,
same as the stock gen_fw_images.py.

Usage: python3 gen_fw_images_43.py [PATH-TO-43-RESET-EXP7.BIN]
       (default: source/samples/43-reset-exp7.bin; writes fw_images.h next to this script)
"""
import hashlib, pathlib, sys, zipfile

HERE = pathlib.Path(__file__).parent
REPO = HERE.parent.parent
EXP7_43 = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "source" / "samples" / "43-reset-exp7.bin"
FIX_ZIP = REPO / "download" / "Y540-Keyboard-Fix.zip"
EXP7_43_SHA = "5beac79cd61e5a0c5258237b2aee89c5d55244ec1cd8416d37edfee4163f8e18"
STOCK44_SHA = "3afec131c6ed70efa0a3f4b601cb799011a582835d371c57fef68af48519e359"

def check(data, var, want_sha):
    assert len(data) == 55296, f"{var}: expected 55296 bytes, got {len(data)}"
    assert hashlib.sha256(data).hexdigest() == want_sha, f"{var}: SHA-256 mismatch"
    return f"static const unsigned char {var}[55296] = {{{','.join(str(b) for b in data)}}};\n"

# fw44 restore image comes from the tracked official ZIP, like gen_fw_images.py.
names = {n.replace(chr(92), '/'): n for n in zipfile.ZipFile(FIX_ZIP).namelist()}
stock44_key = next(k for k in names if k.endswith('/other-firmware/44-original-lenovo.bin') or k == 'other-firmware/44-original-lenovo.bin')
stock44 = zipfile.ZipFile(FIX_ZIP).read(names[stock44_key])

out = check(EXP7_43.read_bytes(), "FW_EXP7", EXP7_43_SHA) + check(stock44, "FW_STOCK44", STOCK44_SHA)
(HERE / "fw_images.h").write_text(out)
print("wrote fw_images.h (exp7-43 + original 44, both SHA-256 verified)")
