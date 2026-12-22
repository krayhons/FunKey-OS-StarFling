# StarFling — Roadmap and Model Plan

StarFling is a FunKey OS fork for the **Anbernic RG Nano only**. It is based on
[L-K-M/FunKey-OS-Starling](https://github.com/L-K-M/FunKey-OS-Starling), which
is a fork of the `rg_nano` branch of
[DrUm78/FunKey-OS](https://github.com/DrUm78/FunKey-OS/tree/rg_nano), which is
a fork of [FunKey-Project/FunKey-OS](https://github.com/FunKey-Project/FunKey-OS).

Repo: https://github.com/krayhons/FunKey-OS-StarFling (default branch `master`,
unmodified fork of Starling 3.1.3 at the start of Phase 0).

## How these plan files work

- `plan.md` (this file) is the roadmap: phases, decisions, guardrails, and the
  model table. Every chat reads it.
- Each phase gets its own brief: `PHASE-1-BOOT.md`, then `PHASE-2-<name>.md`,
  and so on. A chat for a phase reads `plan.md` plus only its own phase file.
  Emulator-core phases get one file and one chat per core.
- Put both in the repo under `docs/starfling/` and add one line to `CLAUDE.md`
  pointing at them, so Claude Code loads them at the start of each session.
- At the end of every chat (or at about 30–40% context left), the agent writes
  `docs/starfling/handoff/<phase>-<date>.md` using the template at the bottom
  of this file.

## Decisions so far

| # | Decision | Source |
|---|---|---|
| D1 | Target device: RG Nano only. Other console branches are out of scope. | K |
| D2 | Phase 1 goal: power-on to interactive menu in **≤ 3.0 s**, and power-on to gameplay on resume in **≤ 3.0 s** (baseline about 6 s on drum86). | K |
| D3 | Boot behaviour stays as upstream: menu if powered off in the menu, the same game if powered off in a game. This is FunKey's existing Instant Play; Phase 1 must keep it. | K |
| D4 | Keep RetroFE as the frontend in Phase 1. A lighter custom launcher is a candidate for a later phase. | K |
| D5 | Build host: WSL2 (Ubuntu 22.04 distro, repo on the WSL ext4 filesystem, not `/mnt/c`). | K |
| D6 | Coding agent: Claude Code. Device in the loop through adb over USB, using Google's Windows `adb.exe` called from WSL2 (usbipd-win does not work with the RG Nano; `DEVLOOP.md` section 4), with K doing power cycles and phone-video timing. Serial is optional (see Phase 1 brief, "Measurement levels"). | K / plan |
| D7 | Keep `.fwu` update compatibility and the `FunKey-` filename prefix (the installed firmware globs `/mnt/FunKey-*.fwu`). | plan |
| D8 | Keep Recovery (`p1`) and the SELECT+START recovery entry working at all times. | plan |
| D9 | **USB-C audio is required** (the RG Nano has no 3.5 mm jack). Keep it, but take it off the boot critical path: deferred loading, smarter detection, event-driven switching (task 1.5a). | K |
| D10 | Reference core for the resume-to-game target: **GBA (gpsp)**. | K |
| D11 | Plan approved 2026-10-22. Phase 0 done 2026-10-23; Phase 1 in progress since (see Status). | K |
| D12 | Boot timing is a runtime switch, not a debug build: marks go to the kernel log while `/mnt/starfling-boot/` exists (handoff 1.1). | plan |
| D13 | Baseline is StarFling 0.1.0 with the 1.1 instrumentation; reference game for the resume path is *Anguna - Warriors of Virtue.gba* on gpSP (handoff 1.2). | K |
| D14 | Changes land as one PR per concern, merged to `master` by local `git merge --no-ff` ("Merge #N: ...") after CI and K's hand checks; each PR adds its row to `DIVERGENCE.md`. | plan |
| D15 | RetroFE patch files are CRLF: move them between clones byte for byte, never with `git format-patch`/`git am` (CI fails "different line endings"; handoff 1.6). | plan |
| D16 | One full build per batch: changes that are ready together share a branch and a PR, one commit per concern. Separate PRs only when one may have to wait. Refines D14. | K |

## Status (updated 2026-12-22, after #70)

Phase 0 is done. Phase 1 is in progress. Times are kernel clock, warm
reboots, median of 5; "menu" = menu accepts input, "game" = `game exec`
on Instant Play resume.

| Point | menu | game | Source |
|---|---:|---:|---|
| Baseline (1.2) | 3.943 s | 2.273 s | `BASELINE.md`, handoff 1.2 |
| `master` through #22 | 2.170 s | 1.180 s | handoff 1.6 |
| `master` through #34, old card | ~1.86 s | 1.032 s | handoff 1.6 |
| `master` `5e00cf0`, re-flashed card | 1.976 s | not measured | handoff 1.7 |
| #37 with #39 and #40 (n=6), same card | 1.791 s | not measured | handoff 1.7 |
| `master` `b3d3be1` (#44), same card | 1.416 s | 0.721 s | handoff 1.7 |
| #48 to #53 (n=6), same card | 1.341 s | not measured | handoff 1.3-2026-12-21 |

The re-flashed card is the reference from now on (the old card was
partly corrupt and laid out differently). With #33, a resumed game's
content is loaded at ~1.49 s (GB) and ~1.55 s (GBA), bounded by the
700 ms amp warm-up. Both D2 targets (<= 3.0 s) are met on the kernel
clock, but not yet from the button: on video the menu was fully drawn
3.81 s after the click (card A, old bootloader). #61 has since taken 0.5 s
off the bootloader; a cold start with it has not been filmed.

- **Merged:** #3, #4, #6-#67, #69, #70 (instrumentation, baseline,
  userspace init, RetroFE patches 0020-0030, SDL lazy keymaps, deadline
  I/O scheduler, `share` directory listing, kernel #19/#20, picoarch
  audio after core load, CI kernel pre-fetch, amp warm-up at codec probe,
  USB headphone crackle fix, menu language option, GameBoy default theme, kernel probe waits,
  lighter emulator cores, U-Boot without the SATA wait, faster power-off,
  pinned cores, matching option lists, upright arcade games, SuperGrafx).
- **Approved, waiting for CI:** #68 (PICO-8 saves), #71 (Recovery logo).
- **Device:** the old card was corrupt and a backup carried it forward
  (K, 2026-12-17); 30 ROMs replaced from RomM, 5 removed. The card was
  re-flashed with master and the backup copied back; a later FAT error
  was repaired with `fsck.fat`. Details in handoff 1.7.
- **Slow starts (1.5 to 3.1 s, 14 of 383 boots): solved, the old 64 GB
  card is at fault.** At times it adds 8 to 10 ms to every read. Two other
  cards had no slow phase and 0 slow starts in 30. Details in handoff
  1.3-2026-12-21-slow-starts.
- **Next steps:** merge #68 and #71, one full image from `master` on card B,
  the release checks in handoff 1.8-2026-12-22, then release 1.0.0.
- **After 1.0:** a good card of 16 GB or more as the new reference; a filmed
  cold start with the new bootloader; a RetroFE that reads less; shorter amp
  warm-up; rest of 1.5a; updating by copying a folder.
- The latest handoff in `handoff/` is the source of truth for device state
  and open hand checks; this table is updated when a handoff lands.

## Guardrails for every phase

1. **Measure before and after every change.** No change merges without a
   before/after boot-timing record (see the Phase 1 brief for the method).
2. **One concern per commit.** Each commit is revertible on its own.
3. **Never regress the safety net:** Recovery boot, `.fwu` update over USB,
   Instant Play save/resume, Favorites, Recently Played, volume and
   brightness restore, low-battery shutdown, USB-C audio.
4. **The SD card is the boot device, so the device is effectively unbrickable.**
   Worst case is reflashing the card from Windows. Keep a known-good card.
5. **Stay readable against upstream.** Prefer new files and small patches over
   rewrites of upstream scripts. Record every intentional divergence in
   `docs/starfling/DIVERGENCE.md`.
6. **One subagent at a time.** The agent asks K before spawning more than
   one, and prefers doing work inline.
7. **No code outside the active phase's scope.** New ideas go into the phase
   file's backlog section.

## Phases

| Phase | Name | Chat(s) | Outcome |
|---|---|---|---|
| 0 | Fork setup and dev loop | 1 | StarFling builds in WSL2, boots on K's RG Nano, adb dev loop works, docs rebranded |
| 1 | Boot-time optimization | 1–3 | Menu ≤ 3.0 s, resume-to-game ≤ 3.0 s, no regressions |
| 2..n | Emulator cores (one per core) | 1 each | Per-core startup, savestate load, and performance; brief written at the start of each |
| later | Lighter launcher (optional) | 1–2 | Only if RetroFE remains the bottleneck after Phase 1 |
| later | Experimental fast-boot (optional) | 1 | U-Boot Falcon mode or a hibernation snapshot, only if Phase 1 misses target |

Phase 0 is short and sits inside the first Phase 1 chat if that is easier; it
is listed separately because every later phase depends on it.

### Phase 0 — Fork setup and dev loop (summary)

- 0.1 Set up WSL2 Ubuntu 22.04, install the README package list, clone to `~/`,
  `make all` (skip `make sdk`; it is only for publishing a toolchain).
- 0.2 Flash the unmodified Starling 3.1.3 image to a spare card and confirm it
  boots on K's RG Nano. **Starling's own README says nothing since 3.0.0
  has run on hardware**, so this is a real test, not a formality.
- 0.3 Rebrand: version string, `CHANGELOG.md` heading scheme
  (`## StarFling-X.Y.Z`), artifact names `FunKey-sdcard-StarFling-*-RG_Nano.img`
  (keep the `FunKey-` prefix), README header. Trim Starling-specific CI that
  K does not use (the GLM/Z.ai review workflow, PR-babysitting rules in
  `CLAUDE.md`).
- 0.4 Dev loop: enable adb on the device (`touch /mnt/adb`), reach it from
  WSL2 with Windows `adb.exe` (usbipd-win does not work, see D6), confirm `adb shell`, `adb push`, `rw`/`ro`. Document the
  loop in `docs/starfling/DEVLOOP.md`.
- 0.5 EXIT RECOVERY baseline: on stock Starling 3.1.3, EXIT RECOVERY once
  stayed in Recovery and needed a hard reset, then worked on the next try
  (handoff `0.1-2026-10-23`). Measure the failure rate (about 10 tries on the
  Kodak 64 GB reference card) and record it here. **Must be done before 1.5
  and 1.6**, so a kernel or U-Boot change can be told apart from this
  upstream baseline (D8).
  **Result (2026-10-23, K): 6 of 7 tries OK**; only the first failed. Treated
  as a one-off. Repeat the same tries after any 1.5 or 1.6 change; a second
  failure reopens this.
  **Second failure (2026-10-23, task 1.1): reopened.** Installing the 1.1
  `.fwu` (auto-update at boot) completed, but the restart out of Recovery
  hung on an inverted (black/white swapped) boot logo with no text for over
  15 minutes. After a power cycle, SELECT+START, USB UNMOUNT and EXIT RECOVERY,
  the new system booted normally; several later reboots, with and without
  boot timing, were fine. Recovery and U-Boot are unchanged from Starling
  3.1.3, so this is still upstream behaviour, now 2 failures in about 9
  Recovery exits. Not in Phase 1 scope until 1.5/1.6; logged in the
  PHASE-1-BOOT backlog.

## Model and task table

Models are Claude Code models. "Effort" is the reasoning effort to set.
"Size" is the expected task size (S < 1 h of agent time, M a few hours, L most
of a chat). Pick the cheapest row that fits; escalate only if the cheaper
model gets stuck twice.

| ID | Task | Model | Effort | Size | Why this model |
|---|---|---|---|---|---|
| 0.1 | WSL2 build setup, first build, fix build breaks | Sonnet | medium | M | Mostly following instructions and reading build logs |
| 0.2 | Verify stock Starling on hardware (K does the flashing) | Haiku | low | S | Checklist only |
| 0.3 | Rebrand version strings, artifact names, CHANGELOG, README | Haiku | low | S | Mechanical edits |
| 0.4 | adb dev loop and `DEVLOOP.md` | Sonnet | low | S | Small scripts and docs |
| 0.5 | EXIT RECOVERY failure-rate baseline (K does the tries) | Haiku | low | S | Checklist and a tally |
| 1.1 | Boot instrumentation (boot-mark tool, bootchart, RetroFE timestamps, log collector) | Sonnet | medium | M | Well-specified scripting |
| 1.2 | Baseline measurement and bottleneck report | Opus | high | M | Judgement: reading timelines and ranking levers |
| 1.3 | Userspace init restructure (fast path, deferred services, direct frontend launch) | Sonnet | high | M | Shell work with many regressions to guard |
| 1.4 | RetroFE startup profiling and fixes (lazy font, scan cache, splash) | Opus (design) then Sonnet (implement) | high / medium | L | C++ patch series against a pinned tag; design needs care |
| 1.5 | Kernel trim and cmdline tuning | Opus | high | M | Driver and device-tree dependencies; easy to break hardware |
| 1.5a | USB-C audio off the critical path (deferred modules, event-driven card switch, resume-path exception) | Opus (design) then Sonnet (implement) | high / medium | M | Hotplug and ALSA edge cases; easy to lose audio silently |
| 1.6 | U-Boot bootcmd and config tuning | Opus | high | M | Bootloader risk; must keep recovery entry |
| 1.7 | Instant Play resume path (game-start ordering) | Sonnet | medium | S | Ordering change in existing scripts |
| 1.8 | Regression pass and release notes | Sonnet (tests), Haiku (notes) | medium / low | M | Checklist execution, then prose |
| 1.9 | (Gated) experimental levers: squashfs root, Falcon mode, snapshot resume | Opus | high | L | Only if 1.3–1.7 miss target; K approves first |
| 2.x | Emulator core N (one chat each) | Sonnet; Opus for the plan of each core | medium / high | M–L | Plan written at the start of each core chat |

## Handoff template

```
# Handoff: <phase> — <date>
## Done (with commit hashes)
## Measurements (table: change, menu ms, game ms, n boots)
## In progress / exact next step
## Decisions made this chat (and why)
## Open questions for K
## Files touched
```
