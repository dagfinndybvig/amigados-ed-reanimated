#!/usr/bin/env python3
"""Run repeatable Ed 1.14 live-verification scenarios under WinUAE."""

import argparse
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMUDIR = os.path.join(REPO, "emulator")
SCRATCH = os.path.join(EMUDIR, "scratch")
WINUAE = os.path.join(EMUDIR, "winuae-inject", "bin", "winuae64.exe")
ADF_PATCH = os.path.join(REPO, "tools", "adf_patch.py")
BOOT_TEST = os.path.join(REPO, "tools", "boot_test.py")
CLEAN_ADF = os.path.join(SCRATCH, "edboot-clean.adf")


SCENARIOS = {
    "sh": {
        "file": "RAM:edtest.txt",
        "inject": ["20:K 45+ 45-", "25:SH"],
        "timeout": 60,
    },
    "type-sh": {
        "file": "RAM:edtest.txt",
        "inject": ["20:alpha", "27:K 45+ 45-", "32:SH"],
        "timeout": 70,
    },
    "m2-sh": {
        "file": "s/StartupII",
        "inject": ["20:K 45+ 45-", "25:M2", "32:K 45+ 45-", "37:SH"],
        "timeout": 60,
    },
    "poem": {
        "file": "RAM:poem.txt",
        "inject": [
            "20:Amiga moonlight on a patient screen",
            "27:the cursor walks a blue and quiet shore",
            "34:each letter wakes one block of light",
            "41:then fades softly toward the sleep of RAM",
            "48:still, before the window closes",
            "55:a tiny line remembers the name of morning",
        ],
        "timeout": 85,
        "keep_running": True,
    },
    "sh-growth": {
        "file": "s/StartupII 10000",
        "inject": [
            "20:K 45+ 45-",
            "25:SH",
            "32: ",
            "36:K 45+ 45-",
            "40:20 A /1234567890123456789012345678901234567890/",
            "52:K 45+ 45-",
            "56:SH",
        ],
        "timeout": 75,
    },
    "backup": {
        "pre_cmds": [
            "CD RAM:",
            "MakeDir t",
            "Echo >RAM:bktest.txt ORIGINAL-CONTENT",
        ],
        "file": "RAM:bktest.txt",
        "post_cmds": [
            "Echo FROM-CONTENT:",
            "Type RAM:bktest.txt",
            "Echo BACKUP-CONTENT:",
            "Type RAM:t/ed-backup",
        ],
        "inject": [
            "20:EDITED-",
            "27:K 45+ 45-",
            "32:X",
        ],
        "timeout": 55,
    },
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario", choices=SCENARIOS)
    ap.add_argument("--interval", type=int, default=5)
    args = ap.parse_args()

    scenario = SCENARIOS[args.scenario]
    startup = os.path.join(SCRATCH, "startup-live-%s.txt" % args.scenario)
    adf = os.path.join(SCRATCH, "edboot-live-%s.adf" % args.scenario)

    with open(startup, "w", newline="\n") as f:
        f.write("Failat 100\n")
        f.write("Echo INJECT-READY\n")
        for line in scenario.get("pre_cmds", []):
            f.write("%s\n" % line)
        f.write("C:Ed %s\n" % scenario["file"])
        for line in scenario.get("post_cmds", []):
            f.write("%s\n" % line)
        f.write("Shell\n")

    patch = subprocess.run(
        [sys.executable, ADF_PATCH, CLEAN_ADF, "s/Startup-Sequence", startup, adf],
        cwd=REPO,
        capture_output=True,
        text=True,
    )
    print(patch.stdout.strip())
    if patch.returncode:
        print(patch.stderr, file=sys.stderr)
        return patch.returncode

    extra_cfg = ["gfx_api=directdraw"]
    host_dir = scenario.get("host_dir")
    if host_dir:
        import shutil
        if os.path.exists(host_dir):
            shutil.rmtree(host_dir)
        os.makedirs(host_dir, exist_ok=True)
        extra_cfg.append("filesystem2=rw,DH0:OUT:%s,0" % host_dir)

    cmd = [
        sys.executable,
        BOOT_TEST,
        adf,
        "live-%s" % args.scenario,
        "--timeout",
        str(scenario["timeout"]),
        "--interval",
        str(args.interval),
        "--keep-all",
        "--exe",
        WINUAE,
        "--config-append",
        "\n".join(extra_cfg),
    ]
    for text in scenario["inject"]:
        cmd.extend(["--inject", text])
    if scenario.get("keep_running"):
        cmd.append("--keep-running")
    rc = subprocess.call(cmd, cwd=REPO)
    if host_dir and os.path.isdir(host_dir):
        print("=== host_dir: %s ===" % host_dir)
        for root, _, files in os.walk(host_dir):
            for fn in sorted(files):
                p = os.path.join(root, fn)
                rel = os.path.relpath(p, host_dir)
                data = open(p, "rb").read()
                print("  %s (%d bytes): %r" % (rel, len(data), data))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
