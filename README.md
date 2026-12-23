[![Build](https://github.com/krayhons/FunKey-OS-StarFling/actions/workflows/build.yml/badge.svg?branch=master)](https://github.com/krayhons/FunKey-OS-StarFling/actions/workflows/build.yml?query=branch%3Amaster)

# StarFling 0.1.0

**FunKey OS for the [Anbernic RG Nano](https://anbernic.com/), tuned for fast
boot, with Favorites.**

StarFling is a fork of
[L-K-M/FunKey-OS-Starling](https://github.com/L-K-M/FunKey-OS-Starling)
(Starling 3.1.3), which adds Favorites to FunKey OS. Mark any game with **Y**
and it appears under **Favorites**, the first entry in the main menu — one list
gathering games from every system, each still launching with its own emulator.
StarFling's own goal is boot time: power-on to menu, and to a resumed game, in
3 seconds or less. The roadmap is in
[`docs/starfling/plan.md`](docs/starfling/plan.md), and every intentional
difference from Starling is listed in
[`docs/starfling/DIVERGENCE.md`](docs/starfling/DIVERGENCE.md).

Starling is a fork of the `rg_nano` branch
of [DrUm78/FunKey-OS](https://github.com/DrUm78/FunKey-OS/tree/rg_nano), which
is itself a fork of
[FunKey-Project/FunKey-OS](https://github.com/FunKey-Project/FunKey-OS). For
what FunKey OS *is*, read
[upstream's README](https://github.com/DrUm78/FunKey-OS/blob/rg_nano/README.md);
this one covers only what Starling and StarFling add and how to install them.

Thanks to [DrUm78](https://github.com/DrUm78), whose Custom OS brought FunKey OS
to the RG Nano and still drives most of what is here, to the FunKey Project for
FunKey OS itself, and to L-K-M for Starling.

Thanks also to [plorpOS](https://github.com/thwonp/plorpOS) by Eric Reinsmidt
and Thwonp, and to its
[picoarch fork](https://github.com/thwonp/picoarch). Working PICO-8 saves,
upright arcade games, SuperGrafx, several emulator speed-ups and option fixes,
the auto power-off and USB mode settings and the screenshots folder come from
there or follow its lead. The changes taken from it are marked in
[`DIVERGENCE.md`](docs/starfling/DIVERGENCE.md).

> **Before you flash:** StarFling is tested on one Anbernic RG Nano. Keep a card
> with a known-good build on it, and read [Recovery](#recovery) first. A worn or
> poor SD card can cause slow starts.

## This build is for the RG Nano and no other console

Upstream keeps **one branch per console**, and they are not interchangeable —
each uses a different kernel:

| Upstream branch | Console | Kernel |
| --- | --- | --- |
| **`rg_nano`** | **Anbernic RG Nano** ← StarFling | **`v1.0-rg-nano`** |
| `master` | FunKey S | `v1.0.3-funkey-s` |
| `q36_mini` | Q36 Mini | |
| `gba_mini` | GBA Mini | |

They also differ in kernel config for both partitions, the buildroot submodule,
and RG Nano-specific audio, GPIO and sysctl init.

**Flashing a build meant for a different console gives a grey screen at power-on
and nothing else** — on Recovery as well as the main OS, because both partitions
carry their own copy of the kernel. Nothing in a checkout tells you which branch
you are on, which is exactly how it happens.

StarFling's filenames therefore carry the console, the version and the fork:

| File | What it is |
| --- | --- |
| `FunKey-sdcard-StarFling-0.1.0-RG_Nano.img` | Full SD card image — installs StarFling, erasing the card |
| `FunKey-rootfs-StarFling-0.1.0-RG_Nano.fwu` | Firmware update — replaces the OS in place, keeping games and saves |
| `FunKey-sdk-StarFling-0.1.0.tar.gz` | Cross-toolchain, only needed to build software *for* the console |

The `FunKey-` prefix is not decoration and must not be removed: the console
finds an update by globbing `/mnt/FunKey-*.fwu`, and that glob runs from the
firmware **already installed**, in `S60recovery`, the recovery menu and
`update_partition`. A name that stops matching is invisible to the device it was
built for. The SDK carries no console because `SDK/` is identical across the
branches — the toolchain genuinely is shared.

## Favorites

**Favorites** is the first entry in the main menu. It is empty until you mark
something.

| Button | Action |
| --- | --- |
| **Y** | Mark the highlighted game as a favorite, or unmark it |
| **X** | Unmark the highlighted game |
| **START** | Switch between favorites and all games, within one system |
| **SELECT + L** / **SELECT + R** | Previous / next playlist |

Pressing **Y** does two visible things: a favorited game keeps a `*` in front of
its name, so you can see what is marked without opening Favorites, and a short
**Added to favorites** / **Removed from favorites** notice appears over the
screen. That notice is the same overlay volume, brightness and screenshots use,
so it shows above every theme, including ones you add yourself.

Inside Favorites the title bar names each game's own system rather than
"Favorites", which is also which emulator is about to run.

Each system keeps its own list and the Favorites menu is assembled from those,
so there is no second list to fall out of sync. Marking a game from inside
Favorites writes back to the system it actually belongs to. The lists live on
the writable partition:

```
/mnt/FunKey/.retrofe/collections/<System>/playlists/favorites.txt
```

so they survive a firmware update. Games launch with their own system's
emulator, whether started from Favorites or from the system's own menu.

All 13 bundled themes ship Favorites artwork. A theme you add yourself needs a
`collections/Favorites/system_artwork/` directory or the entry falls back to a
plain text label; `tools/gen-favorites-artwork.py` generates one.

## Install

Write the `.img` to an SD card — this erases everything on the card:

```bash
sudo dd if=FunKey-sdcard-StarFling-0.1.0-RG_Nano.img of=/dev/sdX bs=4M conv=fsync status=progress
```

> **Check `/dev/sdX` twice.** Naming one of your own disks here destroys it.

[Balena Etcher](https://www.balena.io/etcher/) does the same thing with more
guard rails. Then insert the card and power on; the first boot resizes the
filesystem and creates the swap and share partitions.

## Button map

Everything the launcher listens for, not just the favorites keys. **SELECT + X**
means hold SELECT and tap X. The FunKey S calls this button FN, and so do some
configuration files, such as `/etc/fkgpiod.conf`.

| Button | Action |
| --- | --- |
| **D-pad** | Move through the menus |
| **A** | Open the highlighted system or launch the highlighted game |
| **B** | Back |
| **Y** | Mark the highlighted game as a favorite, or unmark it |
| **X** | Unmark the highlighted game (same as Y on a game that is already marked) |
| **START** | Switch between favorites and all games, within one system |
| **L** / **R** | Jump to the previous / next letter of the alphabet |
| **SELECT + L** / **SELECT + R** | Previous / next playlist |
| **SELECT** (alone) | Launch a random game from the list you are looking at — inside Favorites this means a random favorite |
| **MENU** | Quick menu: volume, brightness, USB sharing, theme, language (English only, or with Chinese), launcher, power down |
| **SELECT + A** / **SELECT + Y** | Volume up / down |
| **SELECT + X** / **SELECT + B** | Brightness up / down |
| **SELECT + L + R** | System statistics overlay |
| **SELECT + UP** | Screenshot |

## Update

Replaces the OS only — games, saves and favorites are kept.

1. Connect the console to your computer over USB.
2. In the launcher press **MENU**, go to **USB MODE**, choose **USB DRIVE** and
   press **A**.
3. Copy `FunKey-rootfs-StarFling-0.1.0-RG_Nano.fwu` onto the drive that appears.
4. **Eject the drive on your computer**, then press **A** twice on the console.

Ejecting first matters: unmounting is what starts the flash, so a copy your
computer has not finished writing would be flashed truncated.

## Recovery

If the console shows a grey screen at power-on and never reaches the launcher,
Recovery is almost certainly intact — an update writes only `/dev/mmcblk0p2`,
and Recovery lives on `p1`.

**Hold SELECT + START while powering on.** u-boot reads the key matrix over I2C and
boots `p1` instead of the flagged partition. Hold the buttons *before* pressing
power: with `bootdelay=0` and `delay=1` it samples once, immediately.

**If that does not work**, set the boot flag from a computer instead. u-boot boots whichever partition is flagged, so this selects
Recovery with no buttons at all, and it is exactly what `normal_mode` does in
reverse (`sfdisk -A /dev/mmcblk0 2`):

Find the card with `diskutil list` on macOS, or `lsblk` on Linux, then:

```bash
diskutil unmountDisk /dev/diskN
sudo fdisk -e /dev/diskN
  flag 1
  write
  quit
```

Either way you land on the recovery menu:

1. Select **USB** and press **A** to mount. The console appears as a drive.
2. Replace the `.fwu` with a known-good one — a StarFling or Starling release, or
   [DrUm78's](https://github.com/DrUm78/FunKey-OS/releases).
3. Eject the drive on your computer, then press **A** again to unmount. That is
   what runs `swupdate`.
4. **EXIT RECOVERY**, which runs `normal_mode` and flags `p2` again — undoing
   the boot-flag change above.

**INFO** is worth opening first: it mounts `p2` read-only and prints the rootfs
version, which tells you whether the filesystem survived at all.

> If the console is unresponsive even from a card you know is good, it can latch
> into a state a power cycle will not clear. Opening it and briefly
> disconnecting the battery resets it.

### Getting logs out

`/usr/games/log.txt` is a symlink to `/tmp/retrofe.log`, and `/tmp` is tmpfs, so
RetroFE's log never survives a power cycle. To capture one, mount `p2`
read-write from a Recovery shell and repoint it at the share partition:

```sh
ln -sf /mnt/retrofe.log /usr/games/log.txt
```

Also redirect the frontend, since `/root/.profile` ends with
`frontend init >/dev/null 2>&1 &` and discards anything printed before that log
is even open. Both files are then readable from the FAT share partition on any
computer.

## Build from source

See [`docs/BUILDING.md`](docs/BUILDING.md). You only need it to change StarFling;
to use it, download a release and follow [Install](#install).

## Branches

| Branch | Console | |
| --- | --- | --- |
| `master` | Anbernic RG Nano | StarFling — based on Starling, which tracks upstream `rg_nano` |
| `funkey-s` | FunKey S | where Favorites was first written; tracks upstream `master`, not maintained |

Favorites itself is device-independent: it touches RetroFE, collections and
theme artwork, none of which the console branches modify. Porting it to
`q36_mini` or `gba_mini` would be the same operation.
