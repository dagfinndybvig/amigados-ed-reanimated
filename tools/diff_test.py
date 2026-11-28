#!/usr/bin/env python3
"""Differential test harness: compare clean-room ed-rs against original Ed 1.14
running under WinUAE (Kickstart 1.3 + Workbench 1.3).

Usage:
  python tools/diff_test.py                  # run full suite (ed-rs + WinUAE)
  python tools/diff_test.py --rust-only      # fast check of ed-rs only
  python tools/diff_test.py exchange-rp ...  # run specific named case(s)
"""

import argparse
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMUDIR = os.path.join(REPO, "emulator")
SCRATCH = os.path.join(EMUDIR, "scratch")
WINUAE = os.path.join(EMUDIR, "winuae-inject", "bin", "winuae64.exe")
ADF_PATCH = os.path.join(REPO, "tools", "adf_patch.py")
BOOT_TEST = os.path.join(REPO, "tools", "boot_test.py")
CLEAN_ADF = os.path.join(SCRATCH, "edboot-clean.adf")
ED_RS = os.path.join(REPO, "ed-rs", "target", "debug", "ed.exe")


CASES = [
    {
        "name": "exchange-rp",
        "tag": "CASEA",
        "initial_lines": ["ALPHA BETA", "DELTA BETA"],
        "commands": ["RP (E /BETA/OMEGA/)", "X"],
        "check_backup": False,
    },
    {
        "name": "block-ops",
        "tag": "CASEB",
        "initial_lines": ["FIRST", "SECOND", "THIRD"],
        "commands": ["M2; BS; BE; M3; IB; M1; DB; X"],
        "check_backup": False,
    },
    {
        "name": "backup-preedit",
        "tag": "CASEC",
        "initial_lines": ["ORIGINAL"],
        "commands": ["I /HEADER/; X"],
        "check_backup": True,
    },
]


def run_ed_rs(case):
    """Run a single case against ed-rs --script and return (from_lines, backup_lines)."""
    if not os.path.isfile(ED_RS):
        raise RuntimeError("ed-rs binary not found at %s (run cargo build)" % ED_RS)
    work = os.path.join(SCRATCH, "diff-rs", case["name"])
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work, exist_ok=True)

    inp = os.path.join(work, "input.txt")
    with open(inp, "w", newline="\n") as f:
        for line in case["initial_lines"]:
            f.write(line + "\n")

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

    from_lines = open(inp, "r").read().splitlines()
    backup_path = os.path.join(work, "t", "ed-backup")
    backup_lines = (
        open(backup_path, "r").read().splitlines()
        if os.path.isfile(backup_path)
        else None
    )
    return from_lines, backup_lines


def run_amiga_batch(cases):
    """Run all selected cases sequentially in a single WinUAE boot and return final OCR text."""
    startup = os.path.join(SCRATCH, "startup-diff.txt")
    adf = os.path.join(SCRATCH, "edboot-diff.adf")

    lines = [
        "Failat 100",
        "CD RAM:",
        "MakeDir t",
    ]
    injects = []
    # First Ed window is ready ~20s after launch; each subsequent session takes ~14s.
    t = 22
    for idx, case in enumerate(cases):
        fname = "RAM:c%d.txt" % idx
        init = case["initial_lines"]
        if len(init) == 1:
            lines.append('Echo >%s "%s"' % (fname, init[0]))
        else:
            parts = []
            for p_i, text in enumerate(init):
                pf = "RAM:p%d_%d" % (idx, p_i)
                lines.append('Echo >%s "%s"' % (pf, text))
                parts.append(pf)
            lines.append("Join %s AS %s" % (" ".join(parts), fname))
        tag = case["tag"]
        lines.append("C:Ed %s" % fname)
        lines.append("Echo %sOUT" % tag)
        lines.append("Type %s" % fname)
        if case["check_backup"]:
            lines.append("Echo %sBAK" % tag)
            lines.append("Type RAM:t/ed-backup")
        for cmd_line in case["commands"]:
            injects.append("%d:K 45+ 45-" % t)
            injects.append("%d:%s" % (t + 4, cmd_line))
            t += 10
        t += 12
    lines.append("Echo DIFFALLDONE")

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

    timeout = t + 25
    cmd = [
        sys.executable,
        BOOT_TEST,
        adf,
        "diff-suite",
        "--timeout",
        str(timeout),
        "--interval",
        "5",
        "--ocr-every",
        "1",
        "--wait-for",
        "DIFFALLDONE",
        "--keep-all",
        "--exe",
        WINUAE,
        "--config-append",
        "gfx_api=directdraw",
    ]
    for inj in injects:
        cmd.extend(["--inject", inj])

    proc = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr, file=sys.stderr)

    m = re.search(r"^final OCR:\s*(.*)$", proc.stdout, re.M)
    if not m:
        raise RuntimeError("No final OCR captured from WinUAE run")
    return m.group(1)


def norm_tokens(text):
    """Normalize uppercase alphanumeric tokens for resilient OCR comparison."""
    return re.findall(r"[A-Z0-9]+", text.upper())


def slice_between(ocr_text, start_marker, end_marker):
    """Extract substring between two marker tokens (case-insensitive)."""
    up = ocr_text.upper()
    s = up.find(start_marker.upper())
    if s < 0:
        return None
    s += len(start_marker)
    e = up.find(end_marker.upper(), s) if end_marker else len(up)
    if e < 0:
        e = len(up)
    return ocr_text[s:e]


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
        from_lines, bak_lines = run_ed_rs(case)
        rs_results[case["name"]] = (from_lines, bak_lines)
        print("[ed-rs] %-15s FROM=%r BAK=%r" % (case["name"], from_lines, bak_lines))

    if args.rust_only:
        return 0

    ocr_text = run_amiga_batch(selected)
    failures = 0

    for idx, case in enumerate(selected):
        name = case["name"]
        tag = case["tag"]
        rs_from, rs_bak = rs_results[name]
        next_tag = selected[idx + 1]["tag"] + "OUT" if idx + 1 < len(selected) else "DIFFALLDONE"
        next_marker = (tag + "BAK") if case["check_backup"] else next_tag
        amiga_from_raw = slice_between(ocr_text, tag + "OUT", next_marker)
        expected_tokens = norm_tokens(" ".join(rs_from))
        actual_tokens = norm_tokens(amiga_from_raw or "")

        ok_from = actual_tokens == expected_tokens
        status = "PASS" if ok_from else "FAIL"
        print(
            "[diff]  %-15s FROM %s | ed-rs=%r | Ed1.14=%r"
            % (name, status, expected_tokens, actual_tokens)
        )
        if not ok_from:
            failures += 1

        if case["check_backup"]:
            amiga_bak_raw = slice_between(ocr_text, tag + "BAK", next_tag)
            exp_bak = norm_tokens(" ".join(rs_bak or []))
            act_bak = norm_tokens(amiga_bak_raw or "")
            ok_bak = act_bak == exp_bak
            bstatus = "PASS" if ok_bak else "FAIL"
            print(
                "[diff]  %-15s BAK  %s | ed-rs=%r | Ed1.14=%r"
                % (name, bstatus, exp_bak, act_bak)
            )
            if not ok_bak:
                failures += 1

    print("---")
    print("Differential suite: %d/%d cases passed (%d assertion failure(s))" % (
        len(selected) - min(failures, len(selected)), len(selected), failures
    ))
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
