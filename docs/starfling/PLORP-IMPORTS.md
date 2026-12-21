# plorpOS → StarFling imports (agent brief)

Written 2026-12-18 from a read of both repos; corrected the same day against
StarFling's source, the local build of 2026-12-17 and the live core repos.
Nothing in this file was tested on the Nano. "Corrections" at the end lists
what changed from the first version.

Everything here follows `plan.md`'s guardrails: measure before and after,
one concern per PR, a `DIVERGENCE.md` row per PR, one subagent at a time,
and **ask K before building**. Nothing in this file is approved to build
until K says so, task by task.

## Sources (read them at these commits; do not vendor whole trees)

| What | Where | Commit | Licence |
|---|---|---|---|
| plorpOS | github.com/thwonp/plorpOS, `main` | `0d1b8fd` (2026-11-30) | MIT, © 2026 Eric Reinsmidt **and** © 2026 Thwonp (keep both lines on anything copied) |
| plorpOS Nano docs | `docs/install-nano.md` | same | MIT |
| nanoshelf (their RG Nano launcher) | `src/nano/nanoshelf.c` (1,924 lines, SDL 1.2), `src/nano/root/frontend`, `src/nano/install-root.sh`, `src/nano/root/asound.conf` | same | MIT |
| Nano build scripts | `mk/nano.mk`, `mk/nano-image.sh`, `mk/nano-payload.sh`, `mk/build-nano-kernel.sh` | same | MIT |
| Arcade title maps | `res/nano/maps/mame2000.txt`, `fbalpha2012.txt` (`set.zip<TAB>title`) | same | data from romset lists |
| picoarch fork | github.com/thwonp/picoarch, branch `plorpos-nano` | `bc7e893` (2026-10-10) | GPL-2.0-or-later |
| Core notes | `NANO-CORES.md` in the fork | same | |
| Core release | `nano-cores-2026.10.1`, zip sha256 `84d78ac36e456804339c0e5e3c7be4e87981c1a8c92f45ae949627791725d19e` (checked) | | each core's own; see `SOURCES.txt` in the zip. fbalpha2012, mame2000, picodrive and snes9x2005 are non-commercial |

The fork is based on DrUm78/picoarch `0fe4612`, which is DrUm78's current
HEAD and what StarFling builds (`PICOARCH_VERSION = HEAD`). Its changes can
be taken without a rebase.

Clone the references read-only outside the repo (e.g. `~/ref/plorpos`,
`~/ref/picoarch`). Do not add them as submodules.

## Where StarFling's cores stand

StarFling does not pin cores: picoarch clones each core's latest commit on
every clean build. So StarFling is already at or past the fork's pins, and
"bump to the fork's pin" would do nothing or go backwards.

"Built" is the local build of 2026-12-17. CI images clone at their own build
time, so the image on the Nano may contain other commits.

| Core | Built by StarFling | Fork's pin | Built vs pin |
|---|---|---|---|
| fake-08 | `814991a2571ad3970e386cef48f3b148aa1c27b9` | same | same |
| fbalpha2012 | `0ce31536bef3162fe7e69ff5f555334ec4913cef` | same | same |
| fceumm | `fb919fb6fa881aaa6279b765d480220579e5c606` | `7a542dab` | 28 newer |
| gambatte | `c29be25df4e65241cb91830f138e2ef93a4cbdbd` | `d9d6cd06` | 27 newer |
| gpsp | `6d362f608b1ea758062c8a0720f921946229ecf6` | `5819380c` | 32 newer |
| mame2000 | `181b42e5da0d2f0c7a2e59244f23633ed594de2e` | same | same |
| mednafen_lynx | `fcdefcfb3c11d6d2e71be076a5d3df2e88ab73ed` | same | same |
| mednafen_ngp | `a50d5ac288a81f2104ddf43195a4efdd15c72227` | same | same |
| mednafen_pce_fast | `2e08e70fdb558ad865b738d48ffab5b03c4716e7` | not pinned (fork ships supergrafx `9c11dcd2`) | n/a |
| mednafen_wswan | `4b01295838ea89e3f1355bbe4cb5cf98aa6108cd` | same | same |
| pcsx_rearmed | `e18c57469424764a191275868fa292da5899cb42` | `c8816799` | 65 newer |
| picodrive | `dbdec263599e9aed2a845899ee7e2c32ee74ef0c` | `1890c293` | 1 newer |
| pokemini | `132111b76343559860532a1ccc094f93f1ed5650` | same | same |
| snes9x2005 | `a79dfe9047e7fec58808aefe48ad2bf499c7af11` | same | same |

The fork's speed figures compare its cores with **FunKey-OS 2.3.0's stock
binaries**, with music playing. They are not StarFling's before/after.

## What the fork has that StarFling lacks

The value is in build flags, patches and option fixes, not versions. All
the fork's patches for fake-08, gambatte, gpsp, mame2000 and picodrive apply
to the commits in the "Built" column (checked with `patch`, not compiled).

| Core | Take | Why |
|---|---|---|
| picodrive | `picodrive_FLAGS = ... NO_ARM_ASM=0` (the fork's line also sets `GIT_REVISION`) | **StarFling's build has no ARM assembly.** Upstream turns it off for picoarch's platform name. The fork measured Virtua Racing at 47 fps without and 118 with |
| mame2000 | `mame2000_FLAGS = USE_CYCLONE=1 USE_DRZ80=1 OPTIMIZE="-Ofast -DNDEBUG -fomit-frame-pointer -mtune=cortex-a7"` | **Same problem:** no Cyclone or DrZ80 code in StarFling's build; the fork's binary has it |
| mame2000 | patch `0005-keep-configured-sample-rate`; `.default_value = "disabled"` for stereo | Some games otherwise mix at ~55.9 kHz, about 2.5x the audio work |
| fake-08, mednafen_lynx | the missing `{ NULL }` at the end of `overrides/<core>.h` | The list is read past its end; caused phantom menu entries on lynx |
| fake-08 | patches 0010–0012 | Cart loaded in load_game, Lua GC during state load, 2 MB Lua cap |
| fceumm | `fceumm_FLAGS = HAVE_HDPACK=0` | ~3% faster in the fork's test; HD packs are no use at 240x240 |
| gambatte | refreshed patch `0001-ghosting-fastest`; regenerated palette overrides | StarFling deletes the old 0001 because it stopped applying |
| gpsp | `overrides/gpsp.h` | Drops `gpsp_save_method`, which the core no longer has. The 32768 Hz default is already in StarFling's build |
| pcsx_rearmed | `overrides/pcsx_rearmed.h` | Drops eight options the core no longer has. `pcsx_rearmed_neon_enhancement_tex_adj_v2` is also gone at StarFling's newer commit; drop it too |
| snes9x2005 | `overrides/snes9x2005.h` | Drops two options the core lacks |
| fbalpha2012 | `overrides/fbalpha2012.h` | Menu values that match the core |
| all | `git submodule update --init --recursive` after the pinned checkout (`f4610f9`) | Needed once cores are pinned |

Two places in StarFling to handle when porting:

- `picoarch.mk`'s `PICOARCH_DROP_STALE_CORE_PATCHES` deletes
  `patches/gambatte/0001-ghosting-fastest.patch`. Remove that line if the
  refreshed patch is taken.
- picoarch patch `0005-cores-without-option-translations` (#44, branch
  `claude/1.5-kernel-probe-waits`) edits `CORE_template` in picoarch's
  Makefile, next to the lines pinning changes. Build on top of it. Check
  after any fceumm or gambatte change that the translations are still left out.

## Acceptance gate per core

From the fork: at most −5% unthrottled speed, +10% frame-time p99 and +2 MB
memory, and every in-game menu option works, including save and load state.
Run-to-run noise is about ±2%.

Compare with **StarFling's own build before the change**, on K's Nano. The
fork's bench is `bench.c`/`bench.h` (commit `35b4368`), hooked into `main.c`;
use it in test builds only.

## Audio: what StarFling already does

1. **Keep OSS emulation in the kernel (1.5, 1.5a).** `PHASE-1-BOOT.md`
   lever (c) lists it as a trim candidate. plorpOS measured SDL playing
   through `/dev/dsp`, handoff 1.7 says the same, and StarFling's SDL looks
   for `/dev/dsp1` to notice USB headphones, so removing OSS breaks at least
   that. Whether it would silence everything is unproven: SDL's driver list
   tries ALSA before OSS. P1 settles which one is open.
2. **DAC volume blast: mostly covered.** Since #40, `audio` and
   `starfling-audio-init` set the saved level with `volume usbaudioinit` and
   skip S50alsa-utils for USB cards. Still untested: cards with no PCM,
   Headphone or Headset control.
3. **DAC routing: no import needed.** StarFling's SDL switches between
   `/dev/dsp` and `/dev/dsp1` itself. plorpOS's `mknod`/`rename` of
   `/dev/dsp` is not needed.
4. **Polling cost.** `audio` is a shell loop every 0.4 s; plorpOS reads
   `/proc/asound/cards` every 2 s from C. The interval is deliberate: the
   level must be set before SDL opens the card, ~0.5 s after finding it. A
   slower poll would bring the volume jump back. The event-driven design in
   1.5a step 3 is still the target.
5. **Speaker clipping.** plorpOS mixes both channels into the mono speaker at
   0.5 each; StarFling's `asound.conf` uses 1 each, which can clip. This
   affects only sound played through ALSA, so decide after P1. It is also
   the likely reason `instant_play` moves `asound.conf` aside for gpSP ("sound
   was saturated"); if so, 0.5 might remove that workaround and its `.BAK`
   backlog item.
6. **Add to the 1.8 checklist:** after unplugging a DAC, adb or usbnet may not
   come back until a restart (plorpOS also saw one spontaneous restart);
   speaker pops on DAC plug and unplug.

## Tasks

Status 2026-12-21 (handoff 1.3-2026-12-21): P1 done without a DAC (games
and RetroFE use `/dev/dsp`); audio item 5 dropped, it changes nothing here;
P5a needed no change (`meta.db` has the names); P5b, P5c, P5d and P5e are
merged as #53, #49 (without usbnet), #51 and #50; the fork's bench is #54.

Sizes as in `plan.md`. Listed in the suggested order.

| ID | Task | When | Model | Effort | Size |
|---|---|---|---|---|---|
| P0 | Clone the references to `~/ref`; add a line under `plan.md`'s "How these plan files work" pointing here | now | Haiku | low | S |
| P1 | With a game running, and again in the menu: `ls -l /proc/<pid>/fd` for picoarch and RetroFE, with and without a DAC. Record whether `/dev/dsp*` or `/dev/snd/*` is open. Then strike OSS from lever (c) and settle audio item 5 | before any further kernel trim | Sonnet | low | S |
| P2 | Update the 1.5a brief and 1.8 checklist from the audio section | now | Sonnet | low | S |
| P3.1 | **Restore ARM assembly in picodrive and mame2000** (flags above), one PR each. Bench before and after. Check for Cyclone/DrZ80 symbols with `readelf -Ws` on the unstripped `.so` | first core work; K to approve doing it inside Phase 1 | Sonnet | medium | S–M |
| P3.0 | **Pin all 14 cores** to the commits StarFling builds at that time (the "Built" column, or a fresh list), with no other change. Record them in the PR. Done when CI is green, the image boots and every system launches one game | now rather than after Phase 1: gpSP, the Phase 1 reference core, already changes with every clean build | Sonnet | medium | M |
| P3.2 | Add the two missing override list ends (fake-08, lynx) | with or after P3.0 | Haiku | low | S |
| P3 | `PHASE-2-CORES.md`: one chat per core. Keep DrUm78's picoarch; do **not** switch `PICOARCH_SITE` to the fork (music page, `PLORPOS_*` env, launch prompt) | Phase 2 start | Opus | medium | S |
| P3.x | Per core: port the rest of the table above, then bench, walk the menu, save and load state. Version bumps are separate PRs, only for a stated reason. Order: gpsp, gambatte, fceumm, snes9x2005, then the rest | Phase 2 | Sonnet (Opus if a core fails the gate) | medium | S–M each |
| P3.rot | Port `bc7e893` (`core.c`, `core.h`, `scale.c`; drops mame2000 patch 0004): vertical MAME 2000 and FBA 2012 games upright. Applies cleanly after StarFling patches 0001–0005 | Phase 2, with mame2000 | Sonnet | medium | S |
| P3.pce | Optional: supergrafx instead of pce_fast. The gain is SuperGrafx games; pce_fast already reads CHD. Bench both; changes `pce_launch.sh` and `PICOARCH_CORES` | Phase 2, only if K wants SuperGrafx | Sonnet | medium | S |
| P4 | Design only: folder-based update for picoarch and cores (below) | after Phase 2 is stable | Opus | high | M |
| P5a | Arcade titles in RetroFE's MAME 2000 and FBA 2012 collections from the title maps. First find out how RetroFE can take them: its ROM scan uses the file name as the title, so this may need a patch or `meta.db` entries | any time | Sonnet | medium | S–M |
| P5b | Auto power-off when idle outside a game (1, 2, 5, 10, 30 min, never). Must not fire during a game or an Instant Play save | backlog, K to approve | Sonnet | medium | M |
| P5c | Choose the USB mode at start (drive, usbnet, adb) from a menu instead of flag files | backlog | Sonnet | low | S |
| P5d | Screenshots to `/mnt/Screenshots` instead of `/mnt/FunKey/snapshots` | backlog, K to approve | Haiku | low | S |
| P5e | StarFling boot logo: replace `drivers/video/logo/logo_funkey_clut224.ppm` (240x240, plain PPM, at most 224 colours) with a kernel patch. Conflicts with Phase 1 lever (a), which suggests dropping the logo; K to choose | backlog | Haiku | low | S |
| P6 | Spike (D4): nanoshelf on a test card with its music code stubbed; compare its menu time with RetroFE's on the same card and build. Report only | "Lighter launcher" phase | Opus | high | M |

RetroFE's menu time to compare against in P6: 1.791 s with #37, #39 and #40
(handoff 1.7); 1.416 s with #44 (kernel probe waits), not merged as of
2026-12-18. Both are medians of 6 warm reboots on the re-flashed card. Do not
use 1.86 s; that was the old card.

## P4 detail: folder update vs `.fwu`

plorpOS's `frontend` compares `/mnt/plorpOS/VERSION` with
`/usr/local/plorpos/VERSION` at start. If they differ it runs the card's
`install-root.sh` under a `notif` and reboots; on failure it writes
`update-failed.log`.

- **Use it for:** picoarch and cores only. It skips Recovery, whose exit has
  failed 2 of about 9 times (`plan.md` 0.5).
- **Keep `.fwu` for:** everything else and all releases (D7).
- **K's direction (2026-12-18): check after boot, the user starts the update.**
  1. After the menu is up, in the late low-priority stage, compare the card's
     `VERSION` with the installed one. Never on the Instant Play resume path,
     never while a game runs.
  2. If they differ, show a `notif` once per boot: "UPDATE vX.Y.Z READY" and
     how to install it.
  3. The user starts it. The design chat picks the trigger: an "INSTALL
     UPDATE" entry shown only while an update is pending (all three menu
     copies: gmenu2x, picoarch `fk_menu.c`, RetroFE `MenuMode.cpp`), or a key
     combination with a confirm step.
  4. Install to a new folder, then `mv` into place, `notif` "DO NOT TURN
     OFF", reboot once. On failure keep the old version and write
     `update-failed.log` to the card.
  5. "Later" leaves the folder on the card; the message returns next boot.
- **Costs:** no fallback if the update itself breaks picoarch (Recovery or a
  `.fwu` is the way back); the rootfs is writable while copying. StarFling's
  cores are separate files in `/usr/games`, not one folder, so the design
  must say how all of them change together. A power loss must leave either the
  old or the new version (test it).
- **Accept:** menu and game start times unchanged with an update pending
  (measured); the update never starts without the user; a failed update boots
  the old version.

## Do not take

- Muse (the music player) and its FFmpeg libraries: RAM and scope.
- plorpOS's image method (patching DrUm78's released image): StarFling builds
  from source.
- plorpOS's picoarch frontend changes beyond P3.rot.

## Open decisions for K

1. P3.1: fix picodrive and mame2000 now, although cores are Phase 2 work?
   (recommended: yes)
2. P3.0: pin the cores? (recommended: yes) `picoarch.mk` argues against it in
   a comment, because pinned cores miss upstream fixes. The case for it:
   before/after measurements and releases need known cores. Update that
   comment if you pin.
3. P3.pce: are SuperGrafx games wanted at all?
4. P5b–P5e: which of these does StarFling want?
5. P6: run the nanoshelf spike, or leave D4 alone?

## Corrections from the first version

- Core work is no longer "bump to the fork's pin"; StarFling is already at or
  past every pin.
- Missing ARM assembly in picodrive **and mame2000** is now its own first task.
- Pinning moved from Phase 2 to now, with `picoarch.mk`'s objection noted.
- pce_fast already reads CHD, so CHD is not a reason to switch.
- The DAC volume and routing findings are marked as covered by #40 and
  StarFling's SDL.
- Removing OSS "would silence every game" is softened to what is known.
- Added: both MIT copyright holders, two more non-commercial cores, the patch
  conflicts, the boot logo conflict and current menu times.
