# AmigaDOS Ed 1.14 — Behavior Specification (draft)

Status: draft, v0.2. Derived from (a) static analysis of the Ed 1.14 binary
extracted from the Workbench 1.3 disk image, (b) documented behavior in the
*AmigaDOS Manual, 2nd edition* (Bantam, 1987) and COMPUTE! issue 73 (June
1986, covering Ed 1.10), and (c) a live verification session (2026-10-11)
running the real Ed 1.14 under Kickstart 1.3 in an emulator. Findings are
tagged: **[BIN]** verified in the binary, **[DOC]** documented in the
manuals, **[LIVE]** verified against the running editor,
**[VERIFY]** still needs confirmation. Where [LIVE] and [DOC] disagree,
[LIVE] wins and the conflict is noted.

## 1. Program identification

- File: `Ed`, 19,564 bytes, located in `c/` on the Workbench 1.3 disk.
- Version string: `Ed 1.14` **[BIN]**; VSTRING-style string `Ed (1.14)` **[BIN]**.
- Load format: old TRIPOS/BCPL load file (magic `0x000003F3`, followed by
  a hunk directory without the standard `HUNK_HEADER` id; nine code hunks
  delimited by `0x3E9`/`0x3F2` markers; 19,400 bytes of m68k code, no
  data/BSS hunks — globals are supplied by the BCPL runtime globvec) **[BIN]**.
- Ed is a BCPL program of TRIPOS heritage, run via the AmigaDOS CLI.

## 2. Invocation

Template: `ED FROM/A,SIZE` **[BIN]** — the binary's ReadArgs template string is
exactly `FROM/A,SIZE` (no `/K` modifier), so the SIZE value may be given
either as a keyword (`ED file SIZE 45000`, as the manual shows) or
positionally (`ED file 45000`) **[BIN]**; the 2nd-ed. manual's OCR shows a
garbled `PBOM/A`, which is `FROM/A`.

- `ED filename` — opens `filename`; if it exists it is loaded and the first
  lines displayed, otherwise a blank screen is presented ("Creating new file"
  **[BIN]**).
- `SIZE n` — text buffer size in bytes. Default: max(40000, file size)
  **[DOC]**; errors: "Invalid number given for SIZE", "SIZE of %N too small"
  **[BIN]**. **Correction from code** **[BIN, code]**: the only size-floor
  constant anywhere in the binary is `0x2710` = 10,000 (three sites in
  seg4; the clamp at seg4+0x010E reads "if computed size >= 10000 use it,
  else 10000"). No 40,000 (`0x9C40`) constant exists — the 40,000 minimum
  in the 1987 manual and the "40K" default in the 1986 COMPUTE! article
  (Ed 1.10) do not match the Ed 1.14 binary; possibly a 1.10-to-1.14
  change **[VERIFY context]**.
- Rejects: "Bad arguments", "Invalid file name", "Unable to obtain
  information about %S", "%S is a directory and cannot be edited" **[BIN]**.
- Opens its own console window via `RAW:0/0/639/199/Ed 1.14` (640x200,
  title "Ed 1.14") **[BIN]**; failure gives "Unable to open window %S"
  **[BIN]**.
- Allocation failure: "Not enough free store" **[BIN]**.

## 3. Screen and buffer model

- Full-screen editor on its own RAW: console window; bottom line is the
  message/command line. Error messages remain until the next command **[DOC]**.
- Vertical scrolling: one line at a time; horizontal: ten characters at a
  time **[DOC]**.
- Line length: maximum 255 characters; longer inserts give "Line too long"
  **[DOC][BIN]**. Input lines longer than the limit are cut on load
  ("Input lines truncated" **[BIN]**).
- Tabs: the TAB key moves to the next tab stop (multiples of the tab
  distance, default 3); no TAB characters are inserted **[DOC]**. TAB
  characters found in an input file are expanded to spaces ("Tabs in input
  file expanded", "Tabs in input file" **[BIN]**).
- The buffer must hold the whole file; "File too big" and "No room in
  buffer" **[BIN]**.
- Files containing binary are rejected: "File contains binary" **[BIN][DOC]**.
- Writing always terminates the file with a linefeed even if the original
  had none **[DOC]**.
- Right margin default is **077** per the SH display **[LIVE][BIN, code]** —
  the 1987 manual states 79 **[DOC]**. Disassembly (`seg4+0x04b2..0x04c2`,
  `seg8+0x01d4..0x033a`) shows there is no hardcoded `77` or `79` constant:
  Ed dynamically queries the console window width via Amiga `CSI 0 q` and
  stores `width - 1` (0-based) in `$374(a2)`, which `SH` displays as `width`.
  Inside `RAW:0/0/639/199/Ed 1.14` with Topaz 8px font and Intuition borders,
  the console reports 77 columns (`077`). Word wrap while typing at the end
  of a line is confirmed live (with `SR 20` set, typed text wrapped into
  successive lines) **[LIVE]**. `EX` disables the right margin for the
  current line.
- Insert-only editing (no overwrite mode) **[DOC]**.

## 4. Immediate commands (special keys)

| Key | Action |
|---|---|
| BACKSPACE / CTRL-H | Delete character left of cursor |
| DEL | Delete character at cursor |
| RETURN / CTRL-M | Split line at cursor; new line starts at left margin |
| CTRL-A | Insert blank line after current line |
| CTRL-B | Delete current line ("Last line deleted" when last line is removed **[BIN]**) |
| CTRL-D | Scroll text down 12 lines (toward top) |
| CTRL-U | Scroll text up 12 lines (toward end) |
| CTRL-E | Cursor to top of screen; if already there, to bottom of screen |
| CTRL-] | Cursor to right edge of current line; if already there, to left edge |
| CTRL-T | Cursor to start of next word |
| CTRL-R | Cursor to space after previous word |
| TAB / CTRL-I | Cursor to next tab position (inserts nothing) |
| CTRL-F | Flip case of character at cursor (non-letters untouched), then advance |
| CTRL-O | Delete to end of word at cursor, or all spaces up to next word |
| CTRL-Y | Delete from cursor to end of line |
| CTRL-V | Redisplay (verify) screen |
| CTRL-G | Repeat the last extended command line |
| ESC / CTRL-[ | Enter extended command mode |
| Arrows | Move cursor one position, scrolling as needed |

Confirmed in `seg2+0x021a..0x02cc` **[BIN, code]**: exact dispatch set is
`0x01` (CTRL-A), `0x02` (CTRL-B), `0x04` (CTRL-D, 12 lines), `0x05` (CTRL-E),
`0x06` (CTRL-F), `0x07` (CTRL-G), `0x08` (BS/CTRL-H), `0x09` (TAB/CTRL-I),
`0x0D` (RETURN/CTRL-M), `0x0F` (CTRL-O), `0x12` (CTRL-R), `0x14` (CTRL-T),
`0x15` (CTRL-U, 12 lines), `0x16` (CTRL-V), `0x19` (CTRL-Y), `0x1B` (ESC),
`0x1D` (CTRL-]), `0x7F` (DEL), and `0x9B` (CSI: `A`/`B`/`C`/`D` arrow keys,
plus `CSI 12;0;0 |` Amiga window-resize event handled at `seg2+0x02dc`/
`0x036c`). Printable characters (`0x20..0x7E` and `0xA0..0xFF`) are inserted;
all other control bytes invoke the bell/error path.

## 5. Extended command mode

- Entered with ESC; input appears on the command line (bottom line).
- Command line terminated by RETURN (back to immediate mode) or ESC (stay in
  extended mode) **[DOC]**.
- Commands are one or two letters, case-insensitive; multiple commands on a
  line are separated by `;` **[DOC]**.
- Strings are delimited by any character that is not a letter, digit, space,
  semicolon, or bracket, e.g. `/text/`, `!text!` **[DOC]**.
- A number before a command is a repeat count, e.g. `4 E /a/b/` **[DOC, LIVE 2026-10-13: `3 A /xx/` inserts three lines in reading order]**.
- Command groups in parentheses may nest: `RP ( P /x/; 3 A/ / )` **[DOC, LIVE 2026-10-13]**.
- `RP` repeats a command/group until an error occurs **[DOC, LIVE 2026-10-13: `RP ( F /b/; A /hit/ )` inserts one hit per match and terminates]**.
- Any repeated/grouped sequence aborts if you type a character, or on error
  ("Commands abandoned" **[BIN]**).
- Unknown input: "Unknown command", "Syntax error" **[BIN]**.

### 5.1 Command list

The complete command set is verified from the dispatch code **[BIN, code]**
(see section 5.4): 15 single-letter commands, `(` and `)` group syntax, and
23 two-letter commands — no undocumented commands exist.

| Command | Action |
|---|---|
| `A /s/` | Insert line with `s` after current line; the cursor moves to the new line (column 0), so consecutive `A` commands insert in reading order **[LIVE, verified 2026-10-13: `A /one/; A /two/` from the end of line 2 yields one/two in order, cursor resting on the first character of the last inserted line]** |
| `B` | Move to bottom of file |
| `BE` | Set block end mark at cursor |
| `BS` | Set block start mark at cursor |
| `BF /s/` | Find `s` searching backwards from cursor |
| `CE` | Cursor to end of current line |
| `CL` | Cursor one position left |
| `CR` | Cursor one position right |
| `CS` | Cursor to start of current line |
| `D` | Delete current line |
| `DB` | Delete marked block |
| `DC` | Delete character at cursor |
| `E /s/t/` | Exchange `s` into `t` (next occurrence; use with RP/count) |
| `EQ /s/t/` | Exchange with query — prompts "Exchange? " **[LIVE]**; Y applies, N skips |
| `F /s/` | Find `s` forward from one place past cursor; failure shows "search failed" **[LIVE]** |
| `EX` | Extend: ignore right margin on current line until cursor moves |
| `I /s/` | Insert line with `s` before current line |
| `IB` | Insert copy of marked block after current line |
| `IF /s/` | Insert file named `s` after current line; the filename is a delimited string - a bare argument yields "Syntax error" **[LIVE 2026-10-13]** |
| `J` | Join current line with next line |
| `LC` | Distinguish upper/lowercase in searches (default) |
| `UC` | Ignore case distinction in searches **[LIVE 2026-10-13: F /BBB/ finds `bbb`; LC restores distinction]** |
| `M n` | Move cursor to line number n, 1-based (e.g. `M503`) **[LIVE 2026-10-13: M2 from top lands on line 2]** |
| `N` | Move to start of next line |
| `P` | Move to start of previous line |
| `Q` | Quit without saving; if edits exist prompts "Edits will be lost - type Y to confirm: " |
| `RP cmd` | Repeat cmd/group until error |
| `S` | Split current line at cursor (like RETURN) |
| `SA [/s/]` | Save buffer to current file, or to filename `s` |
| `SB` | Show block: scroll so block's first line is top of screen |
| `SH` | Show state: file name, tab distance, margins, block marks, buffer usage |
| `SL n` | Set left margin to column n |
| `SR n` | Set right margin to column n |
| `ST n` | Set tab distance to n (default 3); SH readback shows it zero-padded (ST 5 -> 005) **[LIVE 2026-10-13]** |
| `T` | Move to top of file |
| `U` | Undo changes made to the current line only |
| `WB /s/` | Write marked block to file named `s`; filename is a delimited string - a bare argument yields "Syntax error" **[LIVE 2026-10-13]** |
| `X` | Exit: write buffer to file, then quit |

Empty strings in `E` are legal: empty search string inserts the second
string at the cursor; empty second string deletes the found text **[DOC]**.
Margins are ignored while exchanging **[DOC]**.

### 5.2 Block semantics

- `BS`/`BE` mark whole lines (a block cannot start or end mid-line; split
  the line first) **[DOC]**.
- Any change to the text undefines the block marks, except `IB` **[DOC]**.
- After `DB` the block is undefined, so `DB` then `IB` is impossible, but
  `IB` then `DB` works **[DOC]** — verified live: `IB` inserted the copy,
  `DB` deleted it, and a following `IB` failed **[LIVE]**.
- Single-line block: `BS;BE` **[DOC]**, confirmed live (SH then showed both
  block fields holding the line's text) **[LIVE]**.
- Marks used without a marked block: "No block marked" **[BIN]**, observed
  live after the `DB`-then-`IB` sequence **[LIVE]**; bad order:
  "Block incorrectly specified" **[BIN]**; `SH` reports block state
  ("Unset" when undefined) **[BIN][LIVE]**.

### 5.3 Undo semantics

`U` restores the original version of the current line only. Ed keeps a copy
of the current line and commits it when the cursor leaves the line or the
screen scrolls; it does not undo line deletion **[DOC]**.

### 5.4 Command dispatch (code analysis)

Located in segment 6 at 0x07D6–0x0988 **[BIN, code]**
(`tools/disasm_ed.py`, Capstone m68k; census by `tools/call_census.py`):

- The command word is compared as a 32-bit value in `d1` through a binary
  compare tree: single letters as ASCII longs (`'A'`=0x41 ... `'X'=0x58),
  two-letter commands as packed words (`"BS"`=0x4253, `"EQ"`=0x4551, ...).
- The full set found in the tree matches section 5.1 exactly: `(`, `)`,
  A, B, D, E, F, I, J, M, N, P, Q, S, T, U, X (single) and BE, BF, BS, CE,
  CL, CR, CS, DB, DC, EQ, EX, IB, IF, LC, RP, SA, SB, SH, SL, SR, ST, UC,
  WB (two-letter).
- `BF` jumps to the same handler as `F` (0x3BC), and `EQ` to the same as
  `E` (0x370): the one-letter handlers consume an optional second letter
  from the command line.
- All non-matching values fall through to a common path (0x25E),
  the "Unknown command" branch.
- The immediate (CTRL-key) command dispatch sits in segment 2 at
  `seg2+0x021a..0x02cc` **[BIN, code]** (an earlier note misidentified
  segment 8 as the key dispatcher; segment 8 is the Amiga console/CSI output
  driver and `CSI 0 q` window-size query). Complete key map is tabulated in
  section 4.

### 5.5 Runtime interface (BCPL globvec) — code analysis

**Calling convention — CORRECTED** **[BIN, code, cross-verified against the
Type binary]**: `jsr (a5)` is the BCPL CALLPROC mechanism: it calls the
procedure whose pointer is in `a4` (loaded from `off(a2)` — the program's
globals), with `d0`–`d3` holding the first four scalar arguments. A5
points at the runtime call-thunk block (small helpers also live at fixed
A5-relative offsets, e.g. `jsr $10(a5)`, `jsr $12(a5)`), and A6 holds the
BCPL return address (procedures return with `jmp (a6)`). The earlier
census interpretation ("19 distinct function numbers in d0") was
therefore wrong: the d0 values are common first arguments; the function
identity lives in the (a2) global offsets, which the census must be
redone on. Empirical confirmation: a test program entered by the 1.3
Shell with a C-style `jsr -30(a6)` crashed (Software Failure), while
1.3 binaries visibly use the a4/a5 convention above.

**Segment 0 is the globvec initialization** **[BIN, code]**: a fill loop
(`seg0+0x006e..0x007a`) writes `0x474C0003, 0x474C0005, ...` ("GL" + odd
index) into the allocated vector as the standard TRIPOS/BCPL uninitialized-
global sentinel (jumping to an unassigned global triggers a 68000 odd-address
exception whose PC encodes the global number), then calls `globin` (`$70(a2)`)
on each loaded segment's trailer to populate the real procedure pointers.

**Call census** **[BIN, code]**: 545 `jsr (a5)` sites across all nine
segments. Note: an earlier reading of the d0 immediates ("19 distinct
slot offsets") is superseded by the corrected convention above — d0
holds the first scalar argument, not a function number. The meaningful
function census must be keyed on the `(a2)` global offsets from which
the a4 procedure pointers are loaded (to be redone; `tools/call_census.py`
needs that change). The d0 histogram (0, 12, 16, 20, 24, 28, 32, 36, 40,
44, 48, 52, 60, 64, 76, 80, 108, 112, 120, plus direct `jsr $10(a5)` /
`jsr $12(a5)` runtime-helper calls) remains valid data about argument
patterns.

**Open**: naming the runtime procedures requires the live contents of
the process/global vectors. Route tried and ruled out: the WinUAE
built-in debugger is not compiled into release builds (`#ifdef
DEBUGGER`, cfgfile/main.cpp). Route opened: the licensed raw KS 1.3 ROM
is now available (`emulator/kick13.rom`, materialized by the installed
Amiga Forever), enabling full standalone emulation (own WinUAE + patched
boot disk; Ed 1.14 runs and shows "Creating new file" **[LIVE]**).
Current route: a hand-assembled dump tool (`tools/make_gvdump.py`,
1.x ATRM load-file format) injected into the boot disk, writing
`DosLibrary.dl_GV` to `DF0:gv.dump` for host-side extraction. Negative
finding **[BIN, code]**: the byte pair `0x474C` appears nowhere in the ROM
because `0x474Cxxxx` is not a ROM-resolved magic — it is the uninitialized-
global odd-address sentinel written by `seg0` before `globin` fills the
vector (see above).

**Segment roles** **[BIN, code]**: seg0 = globvec initialization; seg1 =
line-buffer engine (word-pointer-indexed line array accessed via `a0`,
buffer state in globals $260–$2C8: base, line count, capacity, gap
pointers; insert/delete/shift loops match the documented line editing
behavior); seg2 = immediate/CTRL-key dispatch, printable input, and
`CSI 12;0;0 |` window-resize handler; seg4 = startup/CLI (ReadArgs, size
validation, window open, initial `CSI 0 q` dimension query); seg6 =
extended-command dispatch and handlers; seg7 = file I/O and the SH display;
seg8 = Amiga console/CSI output driver (`0x9B` sequences) and `CSI 0 q`
window-size query. Two direct runtime helper offsets exist — `jsr $10(a5)`
(5 sites) = 32-bit multiply (`d1 = d1 * d2`, used in decimal parsing and
`used * 100` in `SH`) and `jsr $12(a5)` (13 sites) = 32-bit divide/remainder
(`d1 = d1 / d2`, `d2 = d1 % d2`, used in byte-to-word `/ 4`, tab modulo,
decimal formatting, and `SH` buffer-usage percentage) **[BIN, code]**.

## 6. Files and saving

- `X` save and backup sequence **[BIN, code (`seg6+0x073c..0x07d2`)][LIVE 2026-11-28]**:
  1. deletes any previous `:t/ed-backup`;
  2. renames the pre-edit `FROM` file to `:t/ed-backup` (so `:t/ed-backup`
     preserves the **previous** version of an existing file; for a brand-new
     file, the rename fails harmlessly and no backup is created);
  3. writes the edited buffer to `FROM`;
  4. if writing `FROM` fails, deletes any partial `FROM` and renames
     `:t/ed-backup` back to `FROM` to roll back.
  *(Earlier live runs on 2026-10-11/13 saved `RAM:test` from a write-protected
  `DF0:` cwd, where the rename to `:t/ed-backup` hit the write-protected volume
  and was cancelled while the write to `RAM:test` still succeeded; live run
  `tools/live_ed_verify.py backup` on 2026-11-28 confirmed both cases: a
  brand-new file creates no backup, while editing an existing `RAM:bktest.txt`
  leaves the edited text in `RAM:bktest.txt` and the pre-edit text in
  `RAM:t/ed-backup`.)*
- **Backup path** **[BIN][LIVE]**: `:t/ed-backup` uses AmigaDOS
  leading-colon root-of-current-volume syntax (not the `T:` volume;
  Workbench disks carry a `t` drawer at the volume root).
- If the backup write hits a write-protected volume, AmigaDOS raises the
  system requester ("Volume ... is write protected. Retry/Cancel");
  choosing Cancel leaves the FROM file saved (step 1 already completed) and
  Ed terminates **[LIVE]**.
- The backup persists until the next exit overwrites it **[DOC]**.
- Second live confirmation (2026-10-13): starting Ed from a Shell
  whose current directory was the write-protected Workbench disk,
  `X` saved RAM:test (the FROM file) and then failed the backup
  with the write-protected error - FROM saved, backup target is
  `t/ed-backup` under the cwd, write failure does not undo the save
  **[LIVE]**.
- "Writing to file" message during save; "Error - Disk Full" on write
  failure **[BIN]**.
- `SA` may save to a different filename; `SA` then `Q` equals `X` **[DOC]**.
- `Q` prompts for confirmation only if there are unsaved edits; the prompt
  is "Edits will be lost - type Y to confirm: " **[BIN]**, confirmed live —
  answering N returns to editing **[LIVE]**.
- `IF` inserts any readable file after the current line; `WB` writes the
  marked block to a file, overwriting an existing file of that name
  **[DOC]**.

## 7. Status display (SH)

`SH` replaces the screen with a status panel **[LIVE]**; press any character
to return ("Type any character to continue" **[BIN]**). Observed format
**[LIVE]**:

- Labels: `Editing file`, `Tab distance`, `Left margin`, `Right margin`,
  `Block start`, `Block end`, `Buffer usage` (all seven confirmed as
  **[BIN]** strings; the first scan missed `Right margin` due to the
  padding bug noted in section 8).
- Values are zero-padded three-digit numbers: tab distance default `003`,
  left margin default `001`, right margin default `077`, buffer usage
  `000%` — computed in `seg7+0x10dc..0x1108` as
  `((used_end - buf_start) * 100) / (buf_end - buf_start)` (integer division,
  word-pointer units) **[BIN, code]**. Confirmed live on 2026-11-28
  (`tools/live_ed_verify.py sh-growth`): opening `s/StartupII` with `SIZE 10000`
  and inserting 20 lines of 40 characters displayed `Buffer usage 021%`
  **[LIVE]**.
- `Block start`/`Block end` show the *text* of the marked first/last line
  (truncated to fit), or `Unset` when no block is defined.
- All fields read back correctly after parameter changes: `ST 8` → `008`,
  `ST 111` / `SL 10` / `SR 60` → `111 010 060` **[LIVE]**, which also
  confirms multi-command lines separated by `;` and "command + space +
  number" argument syntax.

## 8. Error and message strings (complete observed set)

Complete string table (corrected 2026-10-11; the first pass had a
word-padding bug in the scanner — `tools/hunk_dump.py` — that skipped
strings following odd-length strings) **[BIN]**:

Startup/CLI (seg4): Unable to obtain information about %S; %S is a
directory and cannot be edited; RAW:0/0/639/199/Ed 1.14; FROM/A,SIZE;
Bad arguments; Invalid number given for SIZE; SIZE of %N too small;
Unable to open window %S; Not enough free store; Invalid file name;
Ed (1.14); File contains binary; File too big.

Editor messages (seg3): Last line deleted; No room in buffer; Creating
new file; Input lines truncated; Top of file; **End of file**; Line too
long; Unknown command; **Unmatched ()**; Commands abandoned; Syntax
error; Unable to open file; **Number expected**; No block marked;
**Cursor inside block**; Block incorrectly specified; **Search failed**
(confirmed live on failed `F`); Tabs in input file expanded; Error.

Save/backup (seg6/seg7): Edits will be lost - type Y to confirm: ;
:t/ed-backup; Writing to file; **Buffer corrupt**; Error - Disk Full;
File contains binary; No room in buffer; Tabs in file expanded; Input
lines truncated; Exchange? ; Unset.

SH display (seg7): Editing file; Tab distance; Left margin;
Right margin; Block start; Block end; Buffer usage; Type any character
to continue.

Newly identified after the scan fix, all relevant to spec behavior:
- "End of file" — the bottom-of-file counterpart of "Top of file"
- "Unmatched ()" — command-group parenthesis mismatch
- "Number expected" — numeric argument missing for M/SL/SR/ST
- "Cursor inside block" — block operation rejected with the cursor
  inside the marked block
- "Search failed" — live-confirmed on failed find (see section 9)

## 9. Live verification notes (2026-10-11 session)

Environment: genuine Kickstart 1.3 ROM (licensed via Amiga Forever), real
Workbench 1.3 disk in DF0:, Ed 1.14 started from the CLI as
`ED RAM:edtest.txt`.

- Ed opens its own console window titled "Ed 1.14" **[LIVE]** (matches the
  binary's `RAW:0/0/639/199/Ed 1.14` string **[BIN]**).
- Ed 1.14 fails to start under Kickstart 3.1 (A1200, 68020) with a
  Software Failure alert ("Program failed (error #87000004)"), while other
  1.3 BCPL commands (SetPatch, Assign, Mount, Resident, LoadWB) run fine
  in the same environment **[LIVE]**. Ed 1.14 requires its contemporary
  Kickstart; the failure under 3.1 is worth pinpointing during disassembly
  (likely a globvec/compat-layer entry).
- The status line sits on the last line of Ed's window; messages remain
  until the next command **[DOC][LIVE]**.
- `ZZ` (unknown command) → "Unknown command" **[LIVE]**.

## 10. Differences from later ED versions

The AmigaOS 2.0+ ED (documented in the 1991 3rd-edition manual) adds mouse
selection, `WITH` command files, function-key display (`DF`), menus (`EM`),
`WIDTH`/`HEIGHT`/`WINDOW`/`TABS` template arguments, and extra commands
(`DL`, `DW`, `EL`, `EP`, `FC`). None of these apply to Ed 1.14.

Confirmed by binary comparison (2026-10-15, see `docs/ed-versions.md`)
**[BIN]**: the 2.x/3.x Ed is a different program (Ed 2.00, V37.11, C-era,
single code hunk) whose template is
`FROM/A,SIZE/N,WITH/K,WINDOW/K,TABS/N,WIDTH=COLS/N,HEIGHT=ROWS/N` and
whose embedded menu table adds `NW`, `OP`, `RK`, `RE`, `VW`, `RX`, `SF`/`DF`
to the 1.14 command set. Ed 1.14's own template remains `FROM/A,SIZE`
(§2). WB 1.2 already shipped Ed 1.14 (byte-identical to WB 1.3's); WB
1.0/1.1 shipped Ed 1.10, which differs from 1.14 only by the disk-full
error, a second tab-expansion message, and seg7 work.

## 11. Open items / next steps

1. Pinpoint why Ed 1.14 fails under Kickstart 3.1's BCPL compat layer.
2. Build an asserted differential test suite comparing `ed-rs --script`
   against original Ed 1.14 via `tools/live_ed_verify.py` (which now
   provides repeatable `directdraw` capture + TCP injection for `sh`,
   `type-sh`, `m2-sh`, `sh-growth`, `backup`, and `poem`).

## 12. Sources

- `materials/workbench13/c/Ed` — Ed 1.14 binary (user's Amiga Forever
  license; do not redistribute).
- *The AmigaDOS Manual*, 2nd edition (Bantam Books, 1987), chapter "ED — The
  Screen Editor" (Internet Archive scan, used for research).
- *The AmigaDOS Manual*, 3rd edition (1991) — consulted to identify OS 2.0
  ED feature additions (not applicable to 1.14).
- COMPUTE! issue 73 (June 1986), "Meet ED: The AmigaDOS Editor" (covers Ed
  1.10; atarimagazines.com).
- Binary string/hunk analysis: `tools/hunk_dump.py` over the raw segments.
