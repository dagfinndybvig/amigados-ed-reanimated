#!/usr/bin/env python3
"""Byte-exact, event-driven differential test harness: compare clean-room ed-rs
against original Ed 1.14 running under WinUAE (Kickstart 1.3 + Workbench 1.3).

Uses WinUAE's filesystem2 host-directory mount (OUT:) for zero-OCR, byte-for-byte
file I/O and event-driven ready/done synchronization, plus the patched WinUAE
TCP key-injection server (127.0.0.1:7765).

Usage:
  python tools/diff_test.py                  # run full suite (ed-rs + WinUAE)
  python tools/diff_test.py --rust-only      # fast check of ed-rs only
  python tools/diff_test.py exchange-rp ...  # run specific named case(s)
"""

import argparse
import os
import re
import shutil
import socket
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMUDIR = os.path.join(REPO, "emulator")
SCRATCH = os.path.join(EMUDIR, "scratch")
WINUAE = os.path.join(EMUDIR, "winuae-inject", "bin", "winuae64.exe")
BASE_UAE = os.path.join(EMUDIR, "atest5.uae")
ADF_PATCH = os.path.join(REPO, "tools", "adf_patch.py")
CLEAN_ADF = os.path.join(SCRATCH, "edboot-clean.adf")
ED_RS = os.path.join(REPO, "ed-rs", "target", "debug", "ed.exe")
INJECT_PORT = 7765


CASES = [
    {
        "name": "exchange-rp",
        "initial_text": "ALPHA BETA\nGAMMA BETA\n",
        "commands": ["RP (E /BETA/OMEGA/)", "X"],
        "check_backup": True,
    },
    {
        "name": "block-ops",
        "initial_text": "ONE\nTWO\nTHREE\n",
        "commands": ["M2; BS; BE; M3; IB; M1; DB; X"],
        "check_backup": False,
    },
    {
        "name": "backup-preedit",
        "initial_text": "ORIGINAL-123\n",
        "commands": ["I /HEADER-001/; X"],
        "check_backup": True,
    },
    {
        "name": "case-and-repeat",
        "initial_text": "alpha 001\nBETA 002\n",
        "commands": ["UC; F /beta/; E /002/999/; LC; 2 A /line/; X"],
        "check_backup": False,
    },
]


def inject_keys(text, port=INJECT_PORT):
    """Send one command/key line to WinUAE's TCP key server."""
    for _ in range(20):
        try:
            s = socket.create_connection(("127.0.0.1", port), timeout=2)
            break
        except OSError:
            time.sleep(0.5)
    else:
        raise RuntimeError("Could not connect to WinUAE inject server on 127.0.0.1:%d" % port)
    s.sendall(text.encode("latin-1", "replace") + b"\n")
    s.settimeout(5)
    reply = s.recv(64)
    s.close()
    if b"OK" not in reply:
        raise RuntimeError("Unexpected inject reply for %r: %r" % (text, reply))


def wait_file(path, timeout=45):
    """Poll until a host-mounted marker file appears."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if os.path.isfile(path):
            return True
        time.sleep(0.25)
    return False


def run_ed_rs(case):
    """Run a single case against ed-rs --script and return (from_bytes, backup_bytes)."""
    if not os.path.isfile(ED_RS):
        raise RuntimeError("ed-rs binary not found at %s (run cargo build)" % ED_RS)
    work = os.path.join(SCRATCH, "diff-rs", case["name"])
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work, exist_ok=True)

    inp = os.path.join(work, "input.txt")
    with open(inp, "wb") as f:
        f.write(case["initial_text"].encode("latin-1"))

    proc = subprocess.run(
        [ED_RS, "--script", "-", "input.txt"],
        input="\n".join(case["commands"]) + "\n",
        text=True,
        cwd=work,
        capture_output=True,
        timeout=30,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "ed-rs failed (%d): %s %s" % (proc.returncode, proc.stdout, proc.stderr)
        )

    from_bytes = open(inp, "rb").read()
    backup_path = os.path.join(work, "t", "ed-backup")
    backup_bytes = open(backup_path, "rb").read() if os.path.isfile(backup_path) else None
    return from_bytes, backup_bytes


def run_amiga_batch(cases):
    """Run all selected cases sequentially in one WinUAE boot using filesystem2 (OUT:).

    Returns dict: name -> (from_bytes, backup_bytes).
    """
    host_dir = os.path.join(SCRATCH, "diff-amiga-out")
    if os.path.exists(host_dir):
        shutil.rmtree(host_dir)
    os.makedirs(host_dir, exist_ok=True)
    os.makedirs(os.path.join(host_dir, "t"), exist_ok=True)

    startup = os.path.join(SCRATCH, "startup-diff.txt")
    adf = os.path.join(SCRATCH, "edboot-diff.adf")
    cfg_path = os.path.join(SCRATCH, "boot-diff-fs2.uae")

    lines = ["Failat 100", "CD OUT:"]
    for idx, case in enumerate(cases):
        fname = "c%d.txt" % idx
        with open(os.path.join(host_dir, fname), "wb") as f:
            f.write(case["initial_text"].encode("latin-1"))
        lines.append("Echo >OUT:ready%d OK" % idx)
        lines.append("C:Ed OUT:%s" % fname)
        if case["check_backup"]:
            lines.append("Copy OUT:t/ed-backup OUT:bak%d.txt" % idx)
        lines.append("Echo >OUT:done%d OK" % idx)
    lines.append("Echo >OUT:alldone OK")

    with open(startup, "w", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    patch = subprocess.run(
        [sys.executable, ADF_PATCH, CLEAN_ADF, "s/Startup-Sequence", startup, adf],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    if patch.returncode != 0:
        raise RuntimeError("adf_patch failed: %s %s" % (patch.stdout, patch.stderr))

    with open(BASE_UAE, "r") as f:
        cfg = f.read()
    cfg = re.sub(r"(?m)^floppy0=.*$", lambda m: "floppy0=" + os.path.abspath(adf), cfg)
    cfg = cfg.rstrip("\r\n") + "\n" + "\n".join([
        "input.magic_mouse=yes",
        "filesystem2=rw,DH0:OUT:%s,-128" % host_dir,
    ]) + "\n"
    with open(cfg_path, "w") as f:
        f.write(cfg)

    t0 = time.time()
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 4  # SW_SHOWNOACTIVATE: never steals focus
    proc = subprocess.Popen([WINUAE, "-f", cfg_path], startupinfo=si)
    try:
        for idx, case in enumerate(cases):
            ready = os.path.join(host_dir, "ready%d" % idx)
            done = os.path.join(host_dir, "done%d" % idx)
            if not wait_file(ready, timeout=45):
                raise RuntimeError("Timed out waiting for Amiga ready%d" % idx)
            # Wait for C:Ed to load from floppy and open its RAW: window
            time.sleep(6.0 if idx == 0 else 4.5)
            for c_i, cmd_line in enumerate(case["commands"]):
                inject_keys("K 45+ 45-")
                time.sleep(1.5)
                inject_keys(cmd_line)
                if c_i + 1 < len(case["commands"]):
                    time.sleep(3.0)
            if not wait_file(done, timeout=30):
                raise RuntimeError("Timed out waiting for Amiga done%d (%s)" % (idx, case["name"]))
        wait_file(os.path.join(host_dir, "alldone"), timeout=15)
        elapsed = time.time() - t0
        print("[amiga] completed %d case(s) in %.1fs (zero-OCR filesystem2)" % (len(cases), elapsed))
    finally:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
        time.sleep(1)

    results = {}
    for idx, case in enumerate(cases):
        from_p = os.path.join(host_dir, "c%d.txt" % idx)
        bak_p = os.path.join(host_dir, "bak%d.txt" % idx)
        from_b = open(from_p, "rb").read() if os.path.isfile(from_p) else None
        bak_b = open(bak_p, "rb").read() if os.path.isfile(bak_p) else None
        results[case["name"]] = (from_b, bak_b)
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="*", help="subset of case names to run")
    ap.add_argument("--rust-only", action="store_true", help="only run ed-rs checks")
    args = ap.parse_args()

    by_name = {c["name"]: c for c in CASES}
    if args.cases:
        selected = []
        for n in args.cases:
            if n not in by_name:
                print("Unknown case: %s (choices: %s)" % (n, ", ".join(by_name)), file=sys.stderr)
                return 2
            selected.append(by_name[n])
    else:
        selected = list(CASES)

    rs_results = {}
    for case in selected:
        from_b, bak_b = run_ed_rs(case)
        rs_results[case["name"]] = (from_b, bak_b)
        print("[ed-rs] %-16s FROM=%r BAK=%r" % (case["name"], from_b, bak_b if case["check_backup"] else None))

    if args.rust_only:
        return 0

    amiga_results = run_amiga_batch(selected)
    failures = 0

    for case in selected:
        name = case["name"]
        rs_from, rs_bak = rs_results[name]
        am_from, am_bak = amiga_results[name]

        ok_from = (rs_from == am_from)
        print("[diff]  %-16s FROM %s | ed-rs=%r | Ed1.14=%r" % (
            name, "PASS" if ok_from else "FAIL", rs_from, am_from
        ))
        if not ok_from:
            failures += 1

        if case["check_backup"]:
            ok_bak = (rs_bak == am_bak)
            print("[diff]  %-16s BAK  %s | ed-rs=%r | Ed1.14=%r" % (
                name, "PASS" if ok_bak else "FAIL", rs_bak, am_bak
            ))
            if not ok_bak:
                failures += 1

    print("---")
    print("Byte-exact differential suite: %d/%d cases passed (%d assertion failure(s))" % (
        len(selected) - min(failures, len(selected)), len(selected), failures
    ))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
