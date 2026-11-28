<img width="657" height="412" alt="neoedpng" src="https://github.com/user-attachments/assets/790eaaa3-c0b1-4561-bb48-50e196b5cd17" />

# Reverse Engineering AmigaDOS Ed

A legal reverse-engineering project studying **Ed**, the full-screen text
editor shipped with classic AmigaOS, with the goal of producing a complete,
publishable behavior specification — and optionally a clean-room
reimplementation.

Target: **Ed 1.14** from **Workbench 1.3** (AmigaOS 1.3, 1988), the classic
BCPL-era editor.

## What is Ed?

Ed is the screen editor that shipped with every classic AmigaOS release
(1.0 through 3.1). Unlike the Workbench Notepad, it has no icon: it is an
AmigaDOS command (`ED <file> [SIZE n]`) run from the CLI. It is a
programmer's editor — no fonts, no styles, no mouse in the 1.x versions —
but with block operations, search/exchange, command grouping, and repeat
counts.

Technically it is an interesting specimen:

- The 1.x Ed is a **BCPL program** descended from TRIPOS, the operating
  system AmigaDOS was built from (written by MetaComCo). It uses the BCPL
  runtime, the globals vector ("globvec"), and DOS packets for file I/O.
- It ships in the **old TRIPOS load format** (magic `0x000003F3` without a
  standard `HUNK_HEADER`), not the regular Amiga executable format —
  the version analyzed here consists of nine `0x3E9`-delimited code hunks,
  19,400 bytes of 68000 machine code, and no data hunks.
- From AmigaOS 2.0 onward, AmigaDOS was rewritten in C and the shipped Ed
  gained new features (mouse selection, command files, menus) — this
  project targets the earlier 1.x lineage.

## Goals

1. **Understand** — how Ed works: startup, buffer model, command language,
   file handling, save/backup behavior.
2. **Document** — publish a behavior specification of Ed 1.14 written in
   our own words, derived from analysis of a lawfully owned binary plus
   the publicly documented (manual) behavior.
3. **(Optional) Reimplement** — a clean-room port in Rust built only from
   the spec, differentially tested against the original in an emulator.

**Distribution posture:** this is a research and historical preservation
project. The repository contains source code and documentation only —
no pre-built binaries are provided. Build from source with `cargo
build --release` (see "Running the clone" below). Pre-built GitHub
releases may be added in the future; the legal analysis supports
both, but source-only keeps the project clearly in the educational
and research space.

## Legal approach

This project is set up to stay on the legal side of the line. The full
argument — copyright status, statutory basis per jurisdiction, and the
hard rules — is stated in **[LEGAL.md](LEGAL.md)**. In brief:

**Lawful source.** The binary under analysis comes from the user's own
**Amiga Forever** license (Cloanto, the current rightsholder of classic
AmigaOS). Reverse engineering a lawfully owned copy for study and
interoperability is broadly permitted (US: *Sega v. Accolade*, DMCA
§1201(f), 17 U.S.C. §117; EU: Directive 2009/24/EC Arts. 5–6; UK: CDPA
s.50B).

**Rules followed throughout:**

1. **Never touch the leaked AmigaOS sources** circulating online. Using
   them would taint the project and turn analysis into infringement.
2. **No redistribution** of the Ed binary, disk images, ROMs, or derived
   listings. Everything in `materials/`, `ref/`, and `af-extract/` stays
   local.
3. **Publish facts, not code.** Command sets, limits, file formats, and
   algorithms described in our own words are not copyrightable; the spec
   and docs are written to be publishable. Disassembled source is not
   published.
4. **Clean-room discipline** for any reimplementation: the spec is written
   by the analysis side; the implementation side sees only the spec.

## How the work is done

1. **Acquire** the target from the licensed Amiga Forever package
   (Workbench 1.3 disk image).
2. **Extract** the disk contents with our own OFS filesystem reader
   (`tools/adf_extract.py`), whose on-disk layout was verified empirically
   against the real image.
3. **Triage** the binary: load-format parsing, segment map, BCPL string
   dump (`tools/hunk_dump.py`).
4. **Cross-reference** the findings with the published AmigaDOS
   manuals (1987 2nd edition documents this era of Ed; later editions
   describe the newer 2.x Ed and were used only to delimit differences).
5. **Write the spec** (`docs/ed-spec.md`), tagging every claim as
   `[BIN]` (verified in binary), `[DOC]` (documented), or `[VERIFY]`.
6. **Verify dynamically** in WinUAE/FS-UAE and with a disassembly pass
   (planned).

## Project layout

```
README.md     this file — project overview and ground rules
LEGAL.md      the legal argument and hard rules
CONTRIBUTING.md clean-room rules for contributors + dev gotchas
BCPL.md       BCPL language reference and the BCPL-specific Gotchas
MANUAL.md     Neo-Ed user manual — usage, error messages, gotchas (section 9)
TODO.md       progress tracker — what is done and what is next
docs/
  ed-spec.md     the behavior specification of Ed 1.14 (main deliverable)
  ed-versions.md version comparison (Ed 1.10 / 1.14 / 2.00)
ed-rs/        the clean-room Rust reimplementation (the clone)
  src/
    buffer.rs    line-buffer model (255-char lines, block marks, wrap)
    cmdline.rs   extended command parser + executor (38 commands)
    screen.rs    testable editor state machine (key -> mode/decision)
    gui.rs       native window (eframe/egui), 640x360, 20 text rows,
                 closes on quit
    headless.rs  --script mode for non-interactive testing
    main.rs      CLI entry, FROM/A,SIZE template
tools/
  README.md        script index + window-automation gotchas
  adf_extract.py   AmigaDOS OFS (DOS\0) ADF extractor, layout-verified
  inspect_adf.py   raw block inspector for ADF images
  hunk_dump.py     TRIPOS/standard Amiga executable parser + string dump
  disasm_ed.py     Capstone m68k disassembler for the Ed binary
  call_census.py   runtime call-site census
  make_gvdump.py   hand-assembled memory-dump tool builder
  make_inject.py   CIA-based keyboard injector builder (input probe)
  make_inject2.py  input.device IND_WRITE keyboard injector builder
  adf_patch.py     patch files inside ADF images (inject test programs)
  boot_test.py     autonomous WinUAE boot/OCR harness
  live_ed_verify.py repeatable Ed 1.14 live test scenarios
  diff_test.py     asserted differential test suite (ed-rs vs Ed 1.14)
  *.ps1            emulator automation harness (screenshot/OCR/keyboard)
ref/          research copies of the AmigaDOS manual text (copyrighted:
              local only, never redistribute)
materials/    files extracted from the Workbench 1.3 disk image
              (copyrighted: local only, never redistribute)
af-extract/   administrative (no-install) extract of the Amiga Forever MSI
emulator/     emulator, ROM, disk images, configs, screenshots
              (copyrighted: local only, never redistribute)
```

## Current state

- Ed 1.14 extracted and triaged; load format identified as the 1.x-era
  Amiga hunk format (ATRM "Amiga Binary File Structure") with nine code
  hunks. Version history across Ed 1.10, 1.14, and 2.00 documented in
  `docs/ed-versions.md`.
- Behavior spec (`docs/ed-spec.md`) **complete and live-verified** under
  genuine Kickstart 1.3: SH display and buffer-usage growth, parameter
  commands, block lifecycle, Q/EQ prompts, word wrap, and verified save/backup
  semantics (`X` moves any pre-edit `FROM` file to `:t/ed-backup` before
  writing the edited buffer, rolling back on write failure).
- Programmatic emulator control is implemented with a patched WinUAE
  build (`gfx_api=directdraw`, TCP key-injection server, and `filesystem2`
  host-directory mounts). `tools/live_ed_verify.py` provides repeatable Ed
  1.14 scenarios (`sh`, `type-sh`, `m2-sh`, `sh-growth`, `backup`, `poem`),
  and `tools/diff_test.py` runs a zero-OCR, byte-exact, event-driven
  differential test suite comparing `ed-rs --script` against original Ed
  1.14 (4/4 cases passing in ~63s).
- Disassembly pass (Capstone): complete extended-command dispatch (`seg6`,
  38 commands, none undocumented) and immediate/CTRL-key dispatch (`seg2`,
  including `CSI 12;0;0 |` window resize); BCPL calling convention (`jsr (a5)`
  CALLPROC, `$10`/`$12(a5)` mul/div helpers, `0x474C` uninitialized-global
  sentinel); segment roles mapped; template corrected to `FROM/A,SIZE`; both
  manual-vs-binary discrepancies explained (right margin dynamically queried
  via `CSI 0 q` -> `077`, SIZE floor `0x2710` = `10,000`).
- **Clean-room Rust reimplementation (`ed-rs/`)**: feature-complete with all
  38 commands (including `U`), buffer model with `SH` buffer-usage accounting,
  block semantics, pre-edit `t/ed-backup` + rollback, `RP` error-abort
  semantics, verified message set, native `eframe`/`egui` window, and headless
  `--script` mode. Covered by 29 passing unit tests (`cargo test` in `ed-rs/`)
  and 3/3 passing differential tests against Ed 1.14 (`tools/diff_test.py`).
- Runtime slot naming parked (not needed for the clone; documented in TODO
  section 7 with resume instructions).

## Running the clone

**Prerequisites:** [Rust](https://rustup.rs) (any recent stable; the
`eframe`/`egui` (native window) and `crossterm` (key codes) are the dependencies). No Amiga ROMs or emulator
needed — the clone is a native Windows/Linux/macOS binary.

**Build:**

```
cd ed-rs
cargo build --release
```

The binary is at `ed-rs/target/release/ed` (`.exe` on Windows).

**Edit a file (interactive):**

```
ed-rs/target/release/ed myfile.txt          # Linux/macOS
ed-rs/target/release/ed.exe myfile.txt     # Windows
```

**Optional buffer size** (keyword or positional; minimum 10,000 bytes,
the binary's `0x2710` clamp; the default is 40,000 bytes - the 1987
manual's figure, larger than the original binary's 10,000 default):

```
ed.exe myfile.txt SIZE 50000
ed.exe myfile.txt 50000
```

**Run a script of Ed commands headlessly** (for testing and CI):

```
ed.exe --script commands.ed myfile.txt
```

Note: the editor opens its own native window (640 wide like the
original Ed screen; 360 tall for 20 text rows). Use `--script` for non-interactive runs. MANUAL.md
section 9 collects the full list of gotchas.

**In the editor:**

| Key | Action |
|---|---|
| type | insert at cursor (word wrap at column 77) |
| arrows | move cursor |
| BACKSPACE / DEL | delete left / at cursor |
| RETURN | split line |
| TAB | next tab stop (distance 3, inserts nothing) |
| CTRL-A | insert blank line after |
| CTRL-B | delete line |
| CTRL-D / CTRL-U | scroll 12 lines toward start / end |
| CTRL-E | top of screen (or bottom if already there) |
| CTRL-F | flip case of letter at cursor |
| CTRL-G | repeat last extended command |
| CTRL-O | delete word or spaces |
| CTRL-R / CTRL-T | previous / next word |
| CTRL-V | redraw |
| CTRL-Y | delete to end of line |
| **ESC** | enter extended command mode |
| ESC + RETURN | execute command, back to typing |
| ESC + ESC | execute command, stay in command mode |

Extended commands: A, B, BE, BF, BS, CE, CL, CR, CS, D, DB, DC, E, EQ,
EX, F, I, IB, IF, J, LC, M, N, P, Q, RP, S, SA, SB, SH, SL, SR, ST, T,
U, UC, WB, X, plus `(` `)` for groups and numbers for repeat counts.
See `docs/ed-spec.md` section 5 for the full reference.

**Note on X:** if the edited file already existed on disk, saving with `X`
moves the pre-edit version to `t/ed-backup` relative to the current directory
before writing the edited buffer (rolling back on write failure). For a
brand-new file, no backup is created.

## Roadmap

Main quest (the product): the behavior specification and the clean-room
Rust clone. Side quest (infrastructure, tracked in TODO 6b): gaining
programmatic control over the emulator - patched boot disks, synthetic
keyboard input, fully autonomous verification runs. The side quest
exists because interactive emulator input is impossible over remote
sessions; it is engineering in service of verification, not a
deliverable, and the clone stands on its own regardless.

- [x] Legal framework and project setup
- [x] Binary extraction and triage
- [x] Behavior spec draft
- [x] Dynamic verification in an emulator (genuine KS 1.3)
- [x] Programmatic WinUAE key injection and repeatable Ed live scenarios
- [x] Disassembly pass: command dispatch verified, calling convention reconstructed
- [x] Clean-room Rust implementation (`ed-rs`): all 38 commands, buffer accounting, pre-edit backup, native window (29 unit tests passing)
- [x] Differential testing: Rust clone vs original in emulator (`tools/diff_test.py`, 4/4 byte-exact cases passing)
- [x] Version comparison (Ed 1.10 / 1.14 / 2.00 — `docs/ed-versions.md`)

## License

The original work in this repository (tools, documentation, specification)
is licensed under the MIT License — see [LICENSE](LICENSE). This covers only
material authored by this project. Ed, AmigaOS, and the manuals referenced
remain the property of their rights holders (see [LEGAL.md](LEGAL.md));
no Commodore/Cloanto material is included in this repository.

---

*Final specification completion, `ed-rs` polish, and live WinUAE differential
verification completed with Google Gemini Neon.*
