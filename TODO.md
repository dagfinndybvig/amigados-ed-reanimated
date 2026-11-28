# TODO.md — Project Progress Tracker

Status legend: [x] done · [ ] to do · [~] in progress · [-] optional / deferred

## 1. Setup and legal

- [x] Project directory and README.md (overview, goals, methodology)
- [x] LEGAL.md — full legal argument, per jurisdiction, with hard rules
- [x] .gitignore excluding copyrighted material (materials/, ref/, af-extract/)
- [x] CONTRIBUTING.md — clean-room rules summary + dev gotchas
      (created 2026-10-12 now that the repo is public)

## 2. Acquisition and extraction (DONE)

- [x] Locate Amiga Forever materials (uninstalled
      `AmigaForever10Plus.msi` + Workbench 3.1 adf/rom in Amiga_setup)
- [x] Administrative install (msiexec /a) of the MSI into af-extract/
- [x] Identify Workbench 1.3 disk image (amiga-os-134-workbench.adf)
- [x] Write OFS extractor (tools/adf_extract.py); on-disk layout verified
      empirically (hash table at 24, file size at 324, next-chain reads)
- [x] Extract all 166 files from Workbench 1.3 to materials/workbench13/
- [x] Extract Ed (c/Ed, 19,564 bytes)

## 3. Triage (DONE)

- [x] Write hunk/triage dumper (tools/hunk_dump.py) supporting both
      standard and old TRIPOS load formats
- [x] Identify load format: old TRIPOS/BCPL, 9 code hunks, 19,400 bytes,
      0x3E9/0x3F2 segment markers
- [x] Identify version: Ed 1.14 (strings "Ed 1.14", "Ed (1.14)")
- [x] Dump full BCPL string table (commands' prompts, errors, window spec
      RAW:0/0/639/199/Ed 1.14, :t/ed-backup, SH status labels)

## 4. Documentation research (DONE)

- [x] COMPUTE! issue 73 (June 1986) Ed 1.10 article — immediate and
      extended command tables
- [x] AmigaDOS Manual 2nd edition (1987) — complete Ed 1.x chapter
      (commands, margins, blocks, undo, save/backup semantics)
- [x] AmigaDOS Manual 3rd edition (1991) — consulted only to identify
      OS 2.0-era additions (mouse, WITH, DF, EM) not present in 1.14

## 5. Behavior specification (DRAFT DONE)

- [x] docs/ed-spec.md v0.1 — full command tables, startup template,
      screen/buffer model, block and undo semantics, save/backup,
      complete observed error-string set; claims tagged
      [BIN]/[DOC]/[VERIFY]
- [x] Convert remaining [VERIFY] tags to [BIN]/[DOC] (2026-11-28: all
      remaining [VERIFY] tags in docs/ed-spec.md resolved by disassembly —
      seg2 key dispatch, seg0 0x474C sentinel, $10/$12(a5) mul/div helpers)

## 6. Verification (LIVE SESSION 2026-10-11 — mostly done)

Environment ended up as: Amiga Forever player (installed) running the real
Workbench 1.3 environment with genuine Kickstart 1.3; Ed driven via
keyboard automation + screenshot/OCR. Note: standalone WinUAE could not
use Cloanto's encrypted (AMIROMTYPE1) ROMs; the AF player decrypts at
runtime.

- [x] Emulation environment with real Kickstart 1.3
- [x] Run Ed 1.14 live; window title "Ed 1.14" confirmed
- [x] SH status display: full field list, defaults (tab 003, left margin
      001, right margin 077 — conflicts with manual's 79), block fields
      show line text / Unset, "Type any character to continue"
- [x] Failed find message: "search failed" (not in static string dump!)
- [x] EQ prompt "Exchange? " + Y applies the exchange
- [x] Block lifecycle: BS;BE / IB / DB, and "No block marked" after DB→IB
- [x] ST/SL/SR with SH readback (111/010/060); semicolon command lines;
      "command space number" syntax
- [x] Word wrap live test (SR 20 → wrapped short lines)
- [x] Q confirmation: "Edits will be lost - type Y to confirm: "; N stays
- [x] X save order + backup path correction: FROM file written first, then
      t/ed-backup relative to the CURRENT DIRECTORY (leading-colon syntax,
      not the T: volume); failed backup on protected volume → DOS
      requester → Cancel → Ed exits with FROM file already saved
- [x] BONUS FINDING: Ed 1.14 fails under Kickstart 3.1 (Software Failure
      #87000004) while other 1.3 BCPL commands run — needs disassembly
      follow-up
- [x] Remaining live tests DONE (2026-10-13, by hand on the host
      machine): M n is 1-based (M2 -> line 2); repeat counts work
      (3 A /xx/ -> three lines in reading order); RP groups
      terminate and insert per match; UC/LC toggle case
      sensitivity; U undoes only until the cursor leaves the line;
      IF and WB require delimited strings (bare argument ->
      "Syntax error" - matches the clone's parser); ST readback
      zero-padded (ST 5 -> 005); t/ed-backup is written under the
      cwd and a write-protected cwd fails the backup AFTER the
      FROM file is saved (second live confirmation)
- [x] Buffer-usage growth readback + positive t/ed-backup content check
      DONE (2026-11-28, via `tools/live_ed_verify.py` with
      `gfx_api=directdraw`):
      - `sh-growth` (`s/StartupII` with `SIZE 10000` + 20 inserted 40-char
        lines) displayed `Buffer usage 021%` live.
      - `backup` + `seg6+0x073c..0x07d2` revealed a spec correction: `X`
        runs `DeleteFile(":t/ed-backup")` -> `Rename(FROM, ":t/ed-backup")`
        -> `write_buffer(FROM)` (with rollback on write failure). So
        `:t/ed-backup` holds the **pre-edit** file (and is not created for
        a brand-new file); confirmed live (`RAM:bktest.txt` = edited,
        `RAM:t/ed-backup` = `ORIGINAL-CONTENT`).
- [ ] Trace DOS packet I/O with the emulator debugger (breakpoints on
      file reads/writes during startup and save)

## 6b. Side quest: programmatic emulator control (2026-10-12 -> OPEN)

**This section is a SIDE QUEST, not a project deliverable.** The main
quest - behavior spec + clean-room Rust clone - reached its MVP
independently of everything below. What follows is the campaign to
gain *programmatic control over the emulator* (patched boot disks,
synthetic input, autonomous verification), which became worth pursuing
only because interactive emulator input is impossible over remote
sessions (RDP and Windows App both break raw-input keyboard and
relative mouse capture). Its payoff is infrastructure: once it works,
the remaining spec [VERIFY] items (A-command, M n, groups/RP, U undo,
IF/WB) and the differential test suite can run unattended, hands-off.
Treat it as a solved-when-convenient engineering track; the clone and
the spec are the product.

Interactive verification is currently BLOCKED by an emulator input
problem on this machine. Everything below was established by experiment:

**Symptom matrix:**

| Path | Result |
|---|---|
| Amiga boots, renders, blinks, runs our patched startup | works (all builds) |
| Screenshot/OCR automation (nofocusshot + cropocr/ocrbox) | works |
| User physical keyboard → emulation | dead (Ed AND the 1> CLI) |
| User physical mouse → Amiga (clicks on icons) | dead ("mouse integration not working well" in AF too) |
| Synthetic SendInput keyboard (sendkeys_fg) | dead (SendKeys itself proven OK elsewhere) |
| PostMessage WM_KEYDOWN (postkeys.ps1) | reaches the GUI, NOT the emulation (raw-input path) |
| Host-level mouse (title bar drag, GUI) | works |
| WinUAE F12 settings GUI | opens (at least once) |

Tested on BOTH the AF-bundled winuae64.exe and the official
open-source WinUAE 6.0.3 (downloaded to emulator/winuae-oss/). Not a
WinUAE-config problem (inactive_pause etc. were set and verified),
not an Amiga problem (boots fully with blinking cursor).

**ROOT CAUSE FOUND: the machine is accessed via Remote Desktop.**
RDP is the classic killer of emulator input: WinUAE reads keyboard
via raw input and mouse in relative capture, both of which break or
behave erratically under RDP input tunneling. This also explains
"mouse integration not working well in Amiga Forever". Yesterday
(Oct 11) everything worked — presumably a locally-attended session.

**Fix for the next session:** do interactive verification while at
the physical machine (or via a non-RDP connection). Optional aids
if RDP must be used: WinUAE Game ports → "Windows mouse"/mousehack
(absolute pointer, no capture); test whether the RDP client's
keyboard reaches the emulation — synthetic SendInput from tool
processes does NOT (confirmed tonight even with mousehack=yes).

Other findings from the session (valuable, keep):

- ed-verify.uae's kick.rom is Kickstart 3.1 (header 0x1114, 512KB),
  NOT 1.3 — that config is the "Ed crashes under KS 3.1" experiment;
  Ed 1.14 fails there with error #87000004. Never use it for live
  Ed work. KS 1.3 = emulator/kick13.rom.
- Patched-boot-disk pipeline VERIFIED LIVE: adf_patch.py edits hold
  (marker text "MARKERZZ 775" appeared in the boot CLI; List s:
  output rendered). Patched disks: edboot-exist*.adf, edboot-marker*.
- edboot-shell.adf drops to an INTERACTIVE CLI (EndCLI removed) —
  the right base for any future interactive session.
- AmigaDOS lock gotcha: Ed cannot open the startup-sequence file
  while it is executing (exclusive locks) → "Creating new file".
  Edit a copy or an unused file instead.
- OSS WinUAE configs: atest3.uae (KS 1.3 + sound off + pause
  options) is the known-good boot config; start-ed.bat launches it.

**Windows App update (later same evening):** synthetic input (keys,
clicks, even the Ctrl+Win+Win reset combo) into the emulation is dead
under Windows App as well, on both the AF player (launched
successfully from our end via its UI: AmigaForever.exe → select
Workbench 1.3 → ENTER) and the OSS build. Host-level UI (player
dialogs, menus via ALT accelerators) IS drivable. A fully
autonomous, input-free pipeline is the way forward:

1. [x] Autonomous boot pipeline proven: patched ADF → boot →
      screenshot/OCR verification → kill → ADF diff/extract
      (marker "MARKERZZ 775" rendered; ADF write-check showed only
      our own patched blocks)
2. [x] Ruled out: AmigaDOS 1.3 has NO `<file` input redirection
      (2.0+ feature) — `C:ED RAM:a <s/CLI-Startup` never opened Ed
      (ReadArgs "Bad arguments", swallowed by Failat 100). Test disk
      edboot-atest.adf kept for reference
3. [~] InputEvent injector (make_inject2.py) � EXTENSIVE PROGRESS
      2026-10-12/13, one bug from working. State:

      PROVEN LIVE on KS 1.3 (each by boot experiment):
      - 1.x ATRM single-hunk load files load and run fine (v0,
        v0pad40/82, redtest, stacktest all clean). The parked
        campaign conclusion "ABI unresolved" was partly an artifact:
        the CLI window closes on EndCLI and hides error messages.
      - Entry = hunk 0 offset 0; rts return works; d0 at rts is the
        CLI return code (must be 0 or the Shell prints
        "C:X failed <code>"; 65535 = garbage d0, NOT a crash).
      - Stack at entry is valid (push/pop test clean).
      - Phase color beacons (color reg 0) work but a Guru requester
        repaints the palette, erasing them.

      ENCODING CONVENTIONS SETTLED (verified vs ROM + docs):
      - Bcc/BSR word form: displacement relative to extension word
        (instruction+2). DBcc: same (self-loop = FFFE). Byte forms
        relative to instruction end (+2).
      - MOVE field order: size[15-12], dest reg[11-9], dest mode
        [8-6], src mode[5-3], src reg[2-0].
      - Key encodings: lea (d16,pc),aN = 41FA..41FD; move.b
        (a2)+,d2 = 144A; move.l a1,(a0) = 2089; move.w #imm,disp(a0)
        = 317C+imm+disp; move.w d2,disp(a3) = 3742+disp; clr.l
        disp(a0) = 42A8+disp; movea.l $4.w,a6 = 2C78 0004.
      - jsr -LVO(a6): OpenDevice=-444 (4EAE FE44), DoIO=-456
        (FE38), CloseDevice=-504 (FE08), OpenLibrary=-552 (FE...228).
        -444 confirmed by 12 call sites in kick13.rom itself.
        V33 corrections (2026-10-14 session, verified vs the ROM
        vector table at 0x1a7c): CloseDevice = -450 NOT -504;
        DoIO = -456 ok; OpenLibrary = -552 ok. ROM linked at
        0x00FC0000 (entry jmp $00FC00D2); ROM functions (file
        offset): OpenDevice 0x6a2, CloseDevice 0x6f0, DoIO 0x718,
        MakeLibrary 0x1528, Disable 0x1428, Permit 0x1436,
        AddDevice 0x690, FindName 0x1696, input.device BeginIO
        0x24cb8, its command table 0x25c9e (17 cmds) + support
        table 0x25ce2, its init 0x25ad0 (vecTable 0x25c8e,
        dataTable 0x25bf4), romtag 0x24c26.
      - OpenDevice registers: a0=devName, d0=unit, a1=ioreq,
        d1=flags (autodoc-confirmed).
      - IOStdReq V33: io_Command=28, io_Flags/Actual=30,
        io_Length=32, io_Data=36, io_Offset=40 (48-byte total OK);
        Message.mn_Length at offset 18 (set to 48 before open).

      SOLVED 2026-10-14: THE ORIGINAL REMAINING BUG WAS AN
      ENCODING TYPO, not a stack overflow. 'lea d16(pc),a0' is 41FA;
      41FB is a1. The ioreq-setup leas were commented 'a0 = ioreq'
      but emitted 41FB, so the 12 clr.l off(a0) writes ran against
      stale a0 (the entry's stacktop pointer), zeroing 48 bytes PAST
      the segment. With 41FA the setup is clean (odclr bisect boot
      passes, machine stable). The private stack is fine.

      2026-10-14 state of the injector (make_inject3.py, diagnostic
      ladder odsetup/odclr/odlea/odbase/odname/oddump/peekvec/
      dump444/dumpod/oddisable/fulldirect):
      - Direct ROM calls WORK from the command context where the
        runtime SysBase trampolines crash: jsr -120(a6) (Disable)
        crashes reproducibly from our context (oddisable probe),
        which poisons every library-vector call including BeginIO's
        reply path (Disable + PutMsg + Permit via the table).
        ROM OpenDevice at 0x00FC06A2 opens timer.device cleanly
        (io_Error = 0; test via io_Error at ioreq+0x1f, NOT d0 -
        the ROM ends with a Permit whose d0 is garbage).
      - Under the LEAN startup input.device is NOT in the device
        list (its own init calls MakeLibrary/OpenDevice through
        the poisoned table); under the FULL AF startup it IS
        (WHITE open-beacon seen in full1-full6 boots).
      - V33 input.device command map: CMD_WRITE(3) dispatches to
        the invalid stub (io_Error=-3); the real event injection
        goes through the ASYNC path (cmds 9/10/11 queue via
        0x24d10, handlers 0x5d02) - all of which reply through
        the poisoned table calls.
      - WinUAE serial TCP bridge (serial_port=TCP://0.0.0.0:1234)
        never opened a listener in any config tried (open
        question); the color-phase beacon channel (custom reg 0
        as a 12-bit display) is the working readback instead.
        Single custom-register writes are repainted by the
        display within a frame - only rewrite spin loops are
        visible to screenshots. ROM/serial port-enable bytes
        copied verbatim from devs/serial.device 0x316.
      - NEXT (two attack paths): (1) bypass the reply entirely:
        inline Forbid/Permit (the ROM's own idiom: addq.b #1,
        $127(a6) at ROM 0x6b4 / subq) + enqueue InputEvents
        directly into input.device's event list (the node's
        internal queue set up by the lib-init at 0x25aea, list at
        node+0x48 per the NEWLIST idiom at 0x25af6); (2) find out
        WHY the trampolines crash in the CLI-command context (dump
        [-120..-115] and its target like dump444 did for -444) -
        note OpenLibrary(-552) reportedly worked in the old
        session, so some trampolines may be intact.

      PREVIOUS NOTE (2026-10-13, superseded):
      HEADLINE: the exec V33 LVO numbering is now DEFINITIVELY
      correct - the vector table was extracted from the ROM (105
      entries at ROM offset 0x1a7c: word offsets relative to the
      table, FFFF-terminated, built by the inline init code) and
      Supervisor(-30), OpenDevice(-444), DoIO(-456), CloseDevice
      (-504), OpenLibrary(-552) all code-verified as their V36+
      counterparts. OpenLibrary("dos.library") runs CLEAN from a
      startup-CLI command (live proof). input.device's Open (-6 at
      file 0x25d16) and Close (-12 at 0x24e52) vectors are each
      4-6 trivial instructions (set io_Unit, opencount+-1) - they
      cannot crash or hang. The FindName helper (0xf81696) is a
      plain list walk. YET OpenDevice("input.device") from the same
      context hangs (no requester, no List output = machine stuck)
      or crashes with task-held.

      LIVE HYPOTHESIS: the BCPL Shell gives commands a tiny stack;
      OpenDevice's call chain pushes ~24 bytes more than
      OpenLibrary's (movem d0-d1 + a2 + a6 saves + nested jsr) and
      overflows it. Fix: switch to a private stack buffer in the
      command's own segment before the exec calls, restore before
      rts. Encodings still to verify from ROM context: move.l
      a7,(a1) (candidates 0x228F/0x224F family - capstone has
      rendering quirks here; cross-check against ROM code), and
      the restore path. The v0/stacktest pea+addq passed but only
      used 4 bytes of stack.

      Also fixed this session: 144A was an illegal encoding
      (move.b (a2)+,d2 is 0x1442 - field order src mode[5-3],
      src reg[2-0]); test-build layout overlap bug (IOREQ label
      inside code region - data must follow code, patch points
      found programmatically); odo3-style beq.s+4 off-by-2.

      Boot matrix tonight (all on edboot.adf + CLI-open startup):
      v0/v0pad40/v0pad82/redtest/stacktest = clean; openlibtest
      (OpenLibrary) = clean with full List output; odo4
      (OpenDevice+CloseDevice+LED) = hang; testA/onekey/inject2 =
      task-held requester. Exec LVO map + input.device vector
      analysis in tools/ notes below.

      INFRASTRUCTURE READY: edboot-inject2.adf (injector in c/Eval,
      CLI-stays-open startup), make_inject2.py (all encodings
      verified), pwshot.ps1 (occluded-window capture), ocrbox.ps1
      (position OCR), adf_patch/adf_extract verified end-to-end.

**Next steps for interactive verification (physical machine):**

1. Next live session: work from the physical machine (no RDP), boot
   edboot-shell.adf via start-ed.bat (drops to an interactive CLI),
   then type `Ed RAM:atest.txt` and run the A-command test:
   LINE1, RETURN, LINE2, ESC, `A /one/; A /two/`, RETURN — the
   order of "one"/"two" in the buffer answers the A-cursor question.
2. The pending live items (A-command cursor, M n, groups/RP, U undo
   live check, IF/WB, differential testing) all depend on this.


**UPDATE 2026-10-15: ROOT CAUSE FOUND - the "poisoned trampolines" were an encoding typo.**

  - 4eaefe88 = jsr -376(a6), NOT jsr -120(a6) (FE88 vs FF88 typo).
    LVO -376 is mid-jump-table -> executes garbage -> crash. Same for
    4eaefe82 = -382 (intended -126). All injector crashes explained.
  - V34 exec LVO truth (verified statically from kick13.rom vector
    table at ROM offset 0x1a7c; entries are signed word offsets,
    entry 0 = LVO -6): Enable=-120, Disable=-126, Forbid=-132,
    Permit=-138, OpenDevice=-444 (ROM 0x6a2), CloseDevice=-450
    (0x6f0), DoIO=-456 (0x718), OpenLibrary=-552 (0x1474).
  - LVO -504 is NOT CloseDevice (it is a move.w #$174,$dff032.l;
    rts stub) - explains the old odo4 "CloseDevice(-504)" hang.
  - SysBase+0x15e = DeviceList, SysBase+0x17a = LibList.

**PIVOT: patched WinUAE sub-project (this machine only).**

  - emulator/winuae-inject/ (gitignored, GPL): WinUAE OSS source
    (github tonioni/WinUAE master) built with VS 2019 BuildTools.
    Third-party deps not in the git tree -> features off in
    sysconfig.h, zlib+libpng vendored /MT, d3dx9 via nuget,
    generated src/stubs.cpp for removed TUs. Full rebuild recipe:
    docs/winuae-inject.md. Binary: bin/winuae64.exe.
  - VERIFIED: boots KS1.3 identically to the stock OSS binary
    (boot_test.py --exe, same color timeline + OCR, 50 FPS).
  - DONE (2026-10-15): injection hook implemented. No new keycode
    plumbing needed - upstream keybuf.cpp already has
    keybuf_inject() (clipboard paste path). Added
    od-win32/inject_server.cpp: TCP listener 127.0.0.1:7765,
    one line per connection -> keybuf_inject() + Return, replies
    OK. Thread starts from WM_CREATE (patch_win32.py); beta
    disclaimer dialog disabled for headless runs (fixbeta.py);
    reconfig.py adds inject_server.cpp to the vcxproj.
  - boot_test.py --inject "SECONDS:TEXT" (repeatable, \n = Enter)
    sends lines to the server. VERIFIED end-to-end on
    edboot-injectcli.adf (fulldirect + Echo INJECT-READY + Shell):
    injected text appears at the 1.3 CLI prompt (OCR + live).
  - Known quirk: PrintWindow shots of the beta build sometimes
    blended frames / odd mode colors; live observation confirms
    typing is correct. The in-emulator injector (make_inject3.py
    lvoprobe) stays shelved - LVO findings above stand alone.
  - NEXT: use `tools/live_ed_verify.py` to expand the [VERIFY] items in
    docs/ed-spec.md mechanically, add asserted screenshot/OCR outcomes,
    and build the Rust-vs-original differential suite.

**UPDATE 2026-11-24: live Ed verification harness added.**
  - `tools/live_ed_verify.py` builds an Ed-specific startup ADF and runs
    named `sh`, `type-sh`, or `m2-sh` scenarios through the patched
    WinUAE TCP injector.
  - The named `poem` scenario injects the six-line poem into
    `RAM:poem.txt` and uses `boot_test.py --keep-running` so WinUAE
    remains open for visual inspection. Repeat with:
    `python tools/live_ed_verify.py poem`.
  - Live frames confirmed Ed 1.14 opens, text can be typed (`alpha`),
    ESC enters command mode, and `SH` renders the original status display.

**UPDATE 2026-10-15 (evening): console.device hook campaign — KS 1.3
findings, blob/asm drift discovered, hook not yet working.**

Goal: make the patched WinUAE's `-conhook` console.device text channel
work on KS 1.3 so CLI output can be captured headless (stdout) instead
of via screenshot/OCR. Upstream WinUAE's consolehook patches
console.device's BeginIO vector to route CMD_WRITE/CMD_READ to the
host; its Amiga-side installer only arms on KS 2+ (RTF_AFTERDOS), so
KS 1.3 needs a custom entry path.

1. Boot failures SOLVED (prerequisite work, earlier today):
   - The "stuck cycling colours" boots were NOT the insert-floppy
     screen; the disks booted DOS, printed the CLI banner, then
     crashed ~42 s in (Exception 3 at c08c3a). Root cause: a bare
     `C:Eval` in the startup-sequence calling a broken custom c/Eval
     (1796 vs standard 1972 bytes) on the edboot-fulldirect /
     edboot-injectcli disk lineage.
   - FIX: emulator/scratch/edboot-clean.adf, built from the
     known-good edboot.adf lineage (only 7 blocks differ) with a
     clean startup-sequence (MakeDir/Assign T:, Mount AUX: and
     NEWCON:, Failat 100, Echo INJECT-READY; ends at interactive 1>).
   - TCP key injection VERIFIED end-to-end on it: injected `Dir\n`
     produced a directory listing at `1>` (user-confirmed live).
   - Benign red herring documented: `Illegal instruction: 4e7b at
     00FC0564` = KS 1.3's own 68010-detection MOVEC; WinUAE skips it
     (it also saturates op_illg's shared `warned` counter to 20).

2. `-conhook` switch added to the patched build (win32.cpp):
   console_emulation=1 + console_hook_only=1, skips the
   consolehook_config prefs wipe. Builds and runs; C-side console
   output path (consolehook_beginio -> console_out_f -> stdout)
   compiles and the console thread starts on hook install.

3. WHY the stock hook never fires on KS 1.3: filesys.asm's
   afterdos_hack() explicitly skips exec < 37 ("KS 1.x does not
   support RTF_AFTERDOS"), and filesys.cpp only emits the
   RTF_AFTERDOS resident for kickstart_version >= 39. So neither
   installer path exists on KS 1.3.

4. FIRST PATCH ATTEMPT (patch_ks1conhook.py, blob level): patch
   afterdos_hack in the assembled blob (filesys_bootrom.cpp) so
   exec < 37 calls consolehook directly (consolehook only needs
   exec: Forbid/FindName('console.device')/Permit + trap $FF38/17).
   Blob bytes verified correct (bsr.w consolehook at 0xb4 -> 0x1f2a,
   bra.s .rsh, nop). RESULT: no effect — no `[conhook] trap17` log
   ever, while the machine boots fine.

5. DIAGNOSTIC THAT CRACKED IT: added a temporary log of EVERY
   $FF38 trap mode at the top of mousehack_done() (filesys.cpp).
   Result on KS 1.3: modes 18, 4, 5 arrive (once each, ~0.65 s,
   right after diagentry) but NEVER mode 17. Mode 18 = heartbeatvblank,
   mode 4/5 = setup_exter's direct calls — so setup_exter RUNS, traps
   work at diag time, and consolehook is simply never called.

6. ROOT CAUSE: **the blob and src/filesys.asm have DIVERGED.** The
   .asm says setup_exter starts with `bsr.w afterdos_hack`, but the
   generated blob's setup_exter does NOT contain that call — a
   scan of the whole blob found ZERO callers of afterdos_hack
   (0x9e). The v1 patch sits in dead code. filesys.asm is
   documentation only; filesys_bootrom.cpp is the ground truth
   (nasm in build.bat is only for CPU-helper .asm objects, the blob
   is NOT regenerated at build time; it is also gitignored, so keep
   the patch scripts idempotent and re-runnable).

7. SECOND PATCH ATTEMPT (patch_ks1vbl.py) — redirect the exter
   vblank path into a trampoline that polls consolehook:
   - v2a (bra.w at 0x8ce over what looked like heartbeatvblank's
     movem prologue): machine reset-looped ~8 s per cycle, grey
     screen. Log: `B-Trap F7CC at 00F008D4` — the bra's displacement
     word was EXECUTED as an opcode.
   - Blob layout truth discovered by disassembly + bsr-target scan:
     setup_exter's `bsr.w heartbeatvblank` (at 0xa10, disp $FEBC)
     targets **0x8d0**, which in the original blob is the movem's
     MASK WORD $F0F8 — an F-line opcode! So the stock flow is:
     enter at 0x8d0 -> line-F exception -> KS 1.3's line-F vector
     (0x2C -> 00FC082A) handler RTEs back to 0x8d2 -> routine body
     runs (move.l d0,d2 / move.l d1,d3 / trap 18 ...). The movem at
     0x8ce NEVER executes (dead except as the exception trigger);
     d0-d3/a0-a4 are in fact not saved by this routine. The B-Trap
     log for the stock $F0F8 is silenced because op_illg's shared
     `warned` counter is already >= 20 from the 4e7b illegals.
   - v2b (current state): bra.w at 0x8d2 (replacing move.l d0,d2 /
     move.l d1,d3) -> trampoline at 0x9e (in the dead afterdos_hack
     zone): save d0-d2/a0-a1/a6, bsr.w consolehook (0x1f2a),
     restore, re-execute move.l d0,d2 / move.l d1,d3, bra.w back to
     0x8d6. All three branch targets machine-verified. Built but
     NOT yet successfully run-verified (last launch attempts were
     interrupted; screen stayed grey — unverified whether that was
     a stale window from v2a).

8. Host-side changes made this session (all built OK):
   - consolehook.cpp: consolehook_ret() made idempotent (guard
     `if (beginio) return;`) — required for any polling design,
     otherwise each poll re-stores chook as the "original" BeginIO
     and the next CMD_WRITE recurses into itself.
   - filesys.cpp: temporary diagnostics — every-$FF38-mode log
     (capped at 40 lines) + trap17-poll log (capped at 3). REMOVE
     before final commit.
   - patch scripts: patch_ks1conhook.py (v1, dead code — superseded),
     patch_ks1vbl.py (v2, idempotent, currently installed in the
     blob). Both keep filesys.asm untouched going forward (drift).

9. NEXT STEPS (design settled, not implemented):
   - heartbeatvblank runs only ONCE (from setup_exter); the real
     per-vblank entry is **kaint** (the INTB_VERTB int server
     heartbeatvblank installs). For a persistent poll, redirect
     kaint's entry the same way: kaint starts right after
     heartbeatvblank's `movem.l (sp)+,d0-d3/a0-a4 / rts`
     (restore mask 4cdf 0f1f + 4e75); its first instructions are
     move.l (a1),a0 / addq.l #1,(a0). Trampoline: save
     d0-d2/a0-a1/a6 (consolehook clobbers exactly those; exec int
     servers require d2-d7/a2-a6 preserved), bsr.w consolehook,
     restore, re-execute the replaced instructions, bra.w back.
     consolehook FindName()s console.device every frame until the
     CLI opens CON:, then patches BeginIO once (host side now
     idempotent). Per-frame cost is one trap + one FindName — fine.
   - Verify v2b first (one-shot consolehook at setup_exter time,
     before console.device exists — expect one trap17 log, no
     functional hook, but proves the trampoline path end to end).
   - Then decide: keep the one-shot as a smoke test and add the
     kaint poller, or go straight to the kaint poller.
   - Config note: run with ABSOLUTE config paths — a relative
     `-f scratch/x.uae` makes WinUAE look in its Configurations
     dir, fail, and open the GUI instead of booting (cost us one
     run: conout7).
   - After hook works: remove the temporary FF38/trap17 diagnostics,
     re-run boot_test.py regression, then commit (winuae-inject is
     gitignored; the patch scripts + docs/winuae-inject.md carry
     the repro).

**UPDATE 2026-10-15 (late): MYSTERY SOLVED — "$F0F8 is eaten by
  WinUAE's PMMU emulation". Supersedes items 7-9 above.**

  The four boots of the evening are all explained by ONE mechanism,
  now confirmed at source level (newcpu.cpp / cpuemu_*.cpp /
  gencpu.cpp): F-line words of the $F0xx family are dispatched to
  mmu_op30(), which reads the opcode PLUS ONE EXTENSION WORD
  (4 bytes total) and — with no MMU configured — handles them as
  a silent no-op (mmu_op30fake_pmove). Other $Fxxx words fall to
  op_illg -> B-Trap log -> Exception(11) -> crash/reset.

  - The pristine blob really does have setup_exter's
    `bsr.w heartbeatvblank` (0xa10, disp $FEBC) landing at 0x8d0 —
    which is the movem's MASK WORD $F0F8. Under WinUAE that word
    is eaten as a 4-byte PMMU no-op (consuming the next word
    `24 00` = move.l d0,d2 as its "extension"), so execution
    resumes at 0x8d4: heartbeatvblank's body runs WITHOUT the movem
    save and without move.l d0,d2. Buggy-but-working blob (would
    crash on real hardware); the blob's layout is drifted 2 bytes
    from src/filesys.asm somewhere before 0x8ce.
  - Evidence matrix (all four runs consistent):
    | run | blob 0x8d0.. | outcome |
    | pristine (conout9/15/17) | $F0F8 + $2400 eaten | boots, mode 18/4/5 fire, NO B-Trap logs even uncapped |
    | v2a bra at 0x8ce (conout11/13) | $F7CC (bra disp) | op_illg B-Trap F7CC -> Exception 11 -> reset loop |
    | v2b bra at 0x8d2 (conout14) | $F0F8 + $6000 (bra opcode) eaten; resume 0x8d4 = $F7C8 (bra disp) | B-Trap F7C8 -> reset loop |
  - Instrumentation used (still in the working tree, exe built
    from it): uncapped B-Trap log (own counter, 200), every-$FF38
    trap log with RETURN ADDRESS (40), trap17 poll log (3).
    Return addresses measured on a pristine boot: mode 18 ->
    00F008EA (blob 0x8e6, jsr inside heartbeatvblank), mode 4 ->
    00F00A24 (0xa20), mode 5 -> 00F017D0 (0x17cc). Blob base =
    00F00004 confirmed twice.
  - Build-order lesson (cost us a full test cycle): the "v2b
    build" at 18:01 had actually compiled v2a bytes — the v2b
    patch wrote the blob at 18:04, AFTER the build. ALWAYS check
    blob mtime < exe mtime after patch_ks1vbl.py && build.bat.

  CORRECT PATCH DESIGN (not yet applied — next session):
  1. Leave 0x8d0-0x8d3 ($F0F8 + its eaten extension) untouched.
  2. Redirect at 0x8d4 (the true first-executed instruction):
     replace `26 01 30 3c` with bra.w -> trampoline
     (disp = 0x9e - (0x8d4+4) = $F7C6). NOT bsr.w — a bsr from
     0x8d4 would return into the middle of `30 3c ff 38`.
  3. Trampoline at 0x9e (dead afterdos_hack zone, verified no
     callers): movem.l d0-d2/a0-a1/a6,-(sp) [48 e7 e0 c2];
     bsr.w consolehook (0x1f2a); movem restore [4c df 43 07];
     re-execute move.l d1,d3 [26 01]; bra.w 0x8d6 (resume at the
     complete `30 3c ff 38`). Trampoline is 4+4+4+2+4 = 18 bytes.
  4. This fires ONCE, at setup_exter (diag time) — console.device
     does not exist yet, FindName fails, harmless. The FUNCTIONAL
     hook still needs the per-vblank poller: kaint (the INTB_VERTB
     server heartbeatvblank installs). kaint's RUNTIME location
     must be found from the runtime ROM, not the drifted asm
     (asm says: right after heartbeatvblank's
     `movem.l (sp)+,d0-d3/a0-a4` [4c df 0f 1f] + rts; body
     starts move.l (a1),a0 / addq.l #1,(a0)). Patch kaint's first
     4 bytes the same way (save/restore d0-d2/a0-a1/a6 around
     consolehook — exec int servers require d2-d7/a2-a6
     preserved; consolehook clobbers exactly d0-d2/a0-a1/a6).
  5. To find kaint reliably: fix the runtime rtarea dump (the
     rtdump.bin instrumentation in filesys_install_code failed to
     produce a file this session — fopen path had MSVC C4129
     escape warnings; rewrite with forward slashes:
     "C:/Users/.../scratch/rtdump.bin") and disassemble the dump.
  6. Host side already done and idempotent: consolehook_ret()
     guard (beginio), so repeated polls are safe.
  7. Working-tree state at shutdown: PRISTINE blob (v2b/v1
     reverted, byte-verified), diagnostics in filesys.cpp /
     newcpu.cpp (capped logs — remove before final commit of the
     sub-project), exe (18:23) built from pristine blob +
     diagnostics. patch_ks1conhook.py = v1 (dead code, superseded,
     keep as history), patch_ks1vbl.py = v2 script (WRONG anchor
     0x8d2 per the model above — next session: change anchor to
     `26 01 30 3c` at 0x8d4 and trampoline per design step 2-3).
  8. Config reminders: ABSOLUTE .uae path (relative opens the GUI);
     kill stray winuae64.exe before relinking (LNK1104).

  **UPDATE 2026-11-24: corrected patch rebuilt and boot regression passed.**
  - `patch_ks1vbl.py` now redirects blob offset `0x8d4`, the first
    instruction WinUAE reaches after its PMMU no-op consumes
    `$F0F8 + $2400`.
  - A rebuilt `emulator/winuae-inject/bin/winuae64.exe` was launched with
    `edboot-clean.adf` through `tools/boot_test.py`.
  - The WinUAE TCP key server received `Echo CONHOOK-V3`, and the CLI
    screenshot/OCR showed `Echo CONHOOK-V3` followed by `CONHOOK-V3`,
    confirming end-to-end synthetic input is working.

## 7. Disassembly pass (IN PROGRESS)

Tooling: Capstone m68k via tools/disasm_ed.py (chosen over Ghidra/IRA for
scriptable pattern analysis; full listing at emulator/ed.asm, 6417 lines).

- [x] Disassembly tooling working (linear disasm + SKIPDATA + immediates
      scan)
- [x] Extended-command dispatch located (seg6 0x07D6-0x0988): binary
      compare tree, 15 single letters + ( ) + 23 two-letter commands —
      exactly matches the spec table, NO undocumented commands; BF shares
      F's handler, EQ shares E's; unknowns fall to common branch
- [x] Template string found in binary: "FROM/A,SIZE" (no /K — SIZE accepts
      positional form)
- [x] String-table scan bug fixed (word-padding); new messages: End of
      file, Unmatched (), Number expected, Cursor inside block,
      Search failed, Buffer corrupt
- [x] BCPL calling convention reconstructed: jsr (a5) = globvec dispatch,
      d0 = byte offset of slot, args in d1-d3/a4; seg0 = globvec init
      filling 0x474Cxxxx GL-glue references (AmigaDOS BCPL glue mechanism)
- [x] Call census (tools/call_census.py): 545 jsr (a5) sites, 19 distinct
      slot offsets (12..120 = globvec entries 3..30) — Ed's complete
      runtime API surface
- [~] Runtime slot naming — PARKED (not needed for the MVP; see 9).
      Last state: gvdump tool v0 (return) and v3 (OpenLibrary) run clean;
      v4 (stack args), v5 (reversed stack), v6 (register args) all crash.
      Next step if ever resumed: read the actual 1.3 dos.library LVO
      entry code from kick13.rom to settle the ABI, instead of guessing.
- [x] Immediate/CTRL-key dispatch (2026-11-28): actually in seg2
      (seg2+0x021a..0x02cc), while seg8 is the console/CSI output driver
      and `CSI 0 q` window-size query; complete key map tabulated in
      docs/ed-spec.md §4 (18 control/special keys + CSI arrows +
      `CSI 12;0;0 |` resize + printable 0x20..0x7E / 0xA0..0xFF)
- [x] Right-margin default (2026-11-28): no hardcoded 77/79 constant —
      seg4+0x04b2..0x04c2 dynamically queries console width via seg8's
      `CSI 0 q` (`width - 1` stored in `$374(a2)`, displayed as `width`
      in SH -> `077` inside `RAW:0/0/639/199/Ed 1.14`)
- [x] Annotate findings back into the spec ([BIN] tags) — done (2026-11-28)
- [-] OPTIONAL AID — BCPL compiler for idiom comparison (researched
      2026-10-11; clearly BCPL-related, hence recorded here):
      compile small test programs with a period-correct BCPL compiler to
      learn compiler idioms (globvec JSR (A5) call patterns, prologues,
      BCPL string layout), then pattern-match against Ed's segments.
      Toolchain options, by provenance:
      1. Original MetaComCo BCPL compiler + ALINK (the tool that built
         Ed, emitting the TRIPOS load format we detect): only cleanly
         available inside the leaked AmigaOS tree — OFF-LIMITS
         (LEGAL.md §4). The 1985 Commodore dev kit shipped Macro
         Assembler/ALINK/C, not the BCPL compiler. Treat as unavailable.
      2. Arnor BCPL Compiler v1.0 (1986): downloaded and inspected — it
         is an AMSTRAD CPC/PCW product (CPCEMU .dsk image, AMSDOS,
         40-track), NOT Amiga software. Contains real BCPL library
         material (MANIFEST, writef/wrch family) useful only as language
         reference. Cannot produce Amiga binaries; would need a CPC
         emulator (WinAPE/Caprice) merely to run. Gray provenance —
         local study only.
      3. Martin Richards' BCPL (cl.cam.ac.uk/~mr10, free, source
         available; includes Cintpos, TRIPOS's descendant): clean
         provenance, but targets Cintcode on modern hosts — producing
         Amiga m68k binaries means porting a code generator.
      Not needed for the spec or the Rust port (clean-room from spec
      only, LEGAL.md §6); pure disassembly aid.

## 8. Version comparison (DONE 2026-10-15)

- [x] Extract Ed from Workbench 1.2 (amiga-os-120-workbench.adf) and diff
      (2026-10-15): WB 1.2's Ed is BYTE-IDENTICAL to WB 1.3's (both
      "Ed 1.14", md5 28f5d85c...); WB 1.0/1.1 ship Ed 1.10
      (byte-identical to each other, md5 78dd2cf0...), which differs
      from 1.14 only by "Error - Disk Full", "Tabs in file expanded"
      and seg7 work. WB 1.0/1.1/1.2 also ship c/Edit; WB 1.3 drops it
- [x] Extract Ed from the 3.1-era install and diff the command set
      against the 1991 manual's list (2026-10-15): the WB 3.1 floppy
      has NO Ed binary (only S/Ed-startup); the OS 2.x-3.x Ed is one
      binary, Ed 2.00 / $VER: ed 37.11 (13.5.91), 25,044 bytes, from
      Cloanto's install tree (Shared/dir/System/C/Ed) - C-era, single
      24,948-byte code hunk + 8-byte data hunk + reloc, template
      FROM/A,SIZE/N,WITH/K,WINDOW/K,TABS/N,WIDTH=COLS/N,HEIGHT=ROWS/N,
      embedded menu table (adds NW OP RK RE VW RX SF/DF). Full report:
      docs/ed-versions.md; binaries in materials/ed-versions/
- [x] Write version-history section (1.10 -> 1.14 -> 2.x -> 3.1)
      (2026-10-15, docs/ed-versions.md)

## 9. Clean-room reimplementation in Rust (IN PROGRESS — started
      2026-10-12, after decision that the MVP does not need the parked
      runtime-internals work)

- [x] Target language: Rust (decided); portable console clone
- [x] Spec is the sole input (LEGAL.md §6 clean-room rule); spec is
      behavior-complete enough for an MVP (commands, screen model,
      buffer limits, margins, block semantics, save/backup, messages)
- [x] ed-rs MVP command engine: all 38 commands, semicolons, repeat
      counts, nested groups, RP loops, block semantics, SH display,
      X/Q/SA/IF/WB, t/ed-backup relative to cwd, verified message set
- [x] Headless --script mode for testing (proven by scripted smoke
      tests: E exchange, RP groups, SH readback, X save + backup)
- [x] TUI interactive testing (2026-10-12): run_loop refactored into a
      testable process_key state machine (no terminal I/O in the logic);
      21 unit tests cover immediate keys, extended command entry, EQ
      confirm Y/N, Q confirm, SH display, CTRL-G repeat, X/Q/Ctrl-C
      exit; live session in a real Windows console (driven via
      sendkeys + screenshot/OCR) verified rendering, typing, SH
      display, Q confirm prompt with N/Y, Ctrl-C, and X saving FROM +
      t/ed-backup
- [x] Bug fixed by the TUI pass: Q with unsaved edits exited without
      asking (quit flag and confirm message were both set); now the
      QuitConfirm prompt is shown first, per spec
- [x] A-command cursor behavior VERIFIED against the original
      (2026-10-13, by hand on the host machine): the cursor moves to
      the newly inserted line at column 0; consecutive A's insert in
      reading order (A /one/; A /two/ from end of line 2 -> one then
      two, cursor on the "t" of "two"). The clone's insert_after
      model was already correct; spec tagged [LIVE]
- [x] Fixed-window TUI (2026-10-13, from live user testing): Neo-Ed
      renders a 12-row window inside the terminal, like the original
      Ed's own 640x200 console window - title bar " Neo-Ed"
      (white-on-black, like the "Ed 1.14" title), 10 text lines,
      status line at the window bottom; CTRL-D/U now scroll one
      window (10 lines), CTRL-E bottom-of-window uses window rows;
      MANUAL 2.2 and 3.5 updated; 21 tests pass
- [x] Window pass 2 (2026-10-13, live feedback): cursor was hidden
      for the whole session (Hide at init, only shown on cleanup) -
      now visible throughout; status line and the SH continue prompt
      are reverse video like the title bar, so the bottom edge of
      the window is clearly visible
- [x] Native window rewrite (2026-10-13): replaced the in-terminal
      crossterm TUI with an eframe/egui native window sized 640x200
      (the original's RAW:0/0/639/199 screen), titled "Neo-Ed", that
      closes when the editor quits. The testable process_key state
      machine and --script headless mode are unchanged; 21 tests pass
- [x] GUI polish pass (2026-10-13): the window close button now
      prompts to save (Y/N) when there are unsaved edits instead of
      silently discarding them; the cursor blinks; line spacing uses
      the font row height (not the glyph height) and the font size
      is chosen to fit the 640x200 window; window is non-resizable
      like the original. 21 tests pass
- [x] GUI bugfix (2026-10-13): status messages (e.g. Unknown command)
      stuck on the status line forever - the GUI never cleared
      ed.last_message the way the old crossterm loop did. Now every
      key press clears it (message persists until the next command,
      spec 3) and mouse-move events no longer clear messages.
      Verified live: ESC zz ENTER shows the message, RIGHT clears it.
- [x] GUI bugfix 2 (2026-10-13): scrolling was lost in the native
      window rewrite (the crossterm Screen::scroll_follow was
      deleted) - the cursor walked off-screen past row 10 and
      b.left was never updated. Ported scroll_follow into gui.rs
      (vertical one line at a time, horizontal ten characters,
      spec 3) with 4 new unit tests; 25 total. Verified live:
      DOWN x14 keeps the cursor visible on the last row.
- [x] Practical default (2026-10-13): buffer SIZE now defaults
      to 40,000 bytes (the 1987 manual's figure) instead of the
      original binary's 10,000; the 10,000 floor is unchanged,
      so explicit SIZE handling stays faithful. README,
      MANUAL sections 2 and 7 updated
- [x] 20-row window (2026-10-13): TEXT_ROWS 10 -> 20; window height
      now derived from the row count (title + rows + status at
      16px rows = 640x360) instead of the original's 640x200
      ten-row screen - a deliberate readability deviation
      (MANUAL 7 item 1); CTRL-D/U scroll a 20-line window.
      25 tests pass; verified live (window height, scroll)
- [x] Differential testing against original in emulator (2026-11-28):
      `tools/diff_test.py` runs `ed-rs --script` and original Ed 1.14
      side-by-side in a single WinUAE boot using `filesystem2` (`OUT:`
      host-directory mount) + event-driven `readyN`/`doneN` host-file
      sync + TCP key injection — zero OCR, byte-for-byte assertions:
      **4/4 cases passing** in ~63s (`exchange-rp`, `block-ops`,
      `backup-preedit`, `case-and-repeat`, incl. `t/ed-backup`). Also
      fixed `patch_ks1vbl.py` (off-by-2 m68k `bra.w`/`bsr.w` displacement
      bug that previously grey-screened `filesystem2`, replaced with a
      Capstone-verified `kaint` poller + cleaned up temporary diagnostics
      in `filesys.cpp`/`newcpu.cpp`). Bonus finding caught by the first
      diff run: in original Ed 1.14, `RP (...)` terminating on
      `Search failed` aborts the rest of the same command line (`ed-rs`
      now matches this).
- [x] SH display: Buffer usage accounting implemented (2026-11-28) using
      the binary's integer-percentage formula (`(used * 100) / size`,
      capped at 100%), plus `X` save/backup updated to match the verified
      pre-edit-backup semantics; unit tests added and MANUAL.md §9 updated
- [-] CRLF files: `\r` is kept as an ordinary character (Amiga
      convention is LF); documented in MANUAL.md §9 — decide whether
      load should normalize CRLF
- [x] U (undo current line) implemented from spec 5.3 — entry-baseline
      model: the baseline resets whenever the cursor enters a line,
      so leaving the line commits the edit; no resurrection of
      deleted/split/joined lines. 4 new tests; headless --script
      verification passed. With U the clone's "38 commands" claim is
      now literally true (U was the one missing command)
- [x] Known --script limitations documented (Q skips confirmation,
      EQ never applies; MANUAL.md §6/§9)

## 10. Open questions

- [x] Does Ed 1.14 accept any template arguments beyond FROM and
      SIZE? RESOLVED (2026-10-15): no - 1.14's template is exactly
      FROM/A,SIZE [BIN]; Ed 2.00's is
      FROM/A,SIZE/N,WITH/K,WINDOW/K,TABS/N,WIDTH=COLS/N,HEIGHT=ROWS/N
- [x] Meaning of the "12;0;0" string in segment 2 — RESOLVED (2026-11-28):
      Amiga console.device window-resize CSI event (`CSI 12;0;0 |`,
      matched at `seg2+0x02dc..0x0362`); triggers `seg2+0x036c` to re-query
      window height/width via `CSI 0 q`, clamp cursor, and redraw
- [x] Confirm whether any WB 1.3-era Ed revision differences exist vs
      the 1987 manual — RESOLVED (2026-11-28): WB 1.2 and WB 1.3 ship
      byte-identical Ed 1.14 (§8); the two manual discrepancies (40K vs
      10,000 size floor, 79 vs 077 right margin) are explained by the
      binary's `0x2710` floor and dynamic `CSI 0 q` width query
