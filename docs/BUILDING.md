# Building StarFling from source

Every route below produces the same files in `images/` and compiles the whole
OS. Budget **~12 GB** of free disk, and for the first build **1.5–3 hours**
natively or **around 4** on an Apple Silicon Mac, where the x86_64 container is
emulated. Later builds only redo what changed.

## Your own working tree, with Docker

To build what is in front of you — local changes, committed or not:

```bash
tools/build-local.sh
```

Only Docker is needed. Not even a checked-out `buildroot/`: it is a submodule,
and the container clones it itself on the first run.

**What the first run does**, in order, so a long silence is legible rather than
worrying:

1. Builds the `starfling-build-env` image from `docker/Dockerfile` — several
   minutes, once ever.
2. Creates a container backed by a Docker volume, and copies your working tree
   into it. The build's output lives in that volume, which is what makes the
   *second* run resume instead of restarting.
3. Clones buildroot inside the container — a few hundred MB, once per volume.
4. Builds Recovery, then FunKey. On an Apple Silicon Mac under emulation this
   was **1h45m** and **~2h15m** respectively; natively it is far quicker.

The terminal shows only buildroot's `>>>` progress lines, because the Makefile
runs it through `brmake`, which sends everything else to `br.log`. On a failure
the script prints the first error out of that log rather than leaving you to
find it, and copies the whole log to the repository root.

**What you get.** On success `images/` is copied back out of the container:

| File | What it is for |
| --- | --- |
| `FunKey-sdcard-StarFling-<version>-RG_Nano.img` | A whole card. See [Install](../README.md#install) — erases the card |
| `FunKey-rootfs-StarFling-<version>-RG_Nano.fwu` | An update that keeps games, saves and favorites. See [Update](../README.md#update) |

`make -s print-artifacts` prints the exact names for the current version.

**Rebuilding after a change.** Run the same command; buildroot rebuilds only
what your change touched, which for a launcher edit is minutes rather than
hours. Useful variations:

| Command | |
| --- | --- |
| `tools/build-local.sh image update` | Any Makefile target, instead of `all` |
| `tools/build-local.sh FunKey/retrofe-dirclean image update` | Force one package to rebuild from scratch |
| `tools/build-local.sh BR2_JLEVEL=1 all` | Build serially — see the job-server note below |
| `tools/build-local.sh --log` | Reread the last failure's `br.log` |
| `tools/build-local.sh --shell` | A shell in the build tree, as it stands |
| `tools/build-local.sh --reset` | Throw the build state away and start over |

Deleting a file from your tree deletes it in the container too: the copy clears
the source out first and lays your tree down whole, so a renamed patch cannot
linger and be applied twice under two names. Only the build's output survives.

> **Do not run `make sdk` to get an image.** `sdk` and `all` are independent:
> the OS build downloads its cross compiler (`BR2_TOOLCHAIN_EXTERNAL_URL`),
> while `make sdk` builds a *new* toolchain from source to publish as a release
> artifact for people writing software for the console. CI runs `make sdk all`
> because it publishes that artifact. Locally `sdk` is an hours-long gcc
> bootstrap — emulated, on an Apple Silicon Mac — that produces nothing you need
> to flash a card.

> **Some packages stop on make's job server, and the script handles it.**
> Under x86_64 emulation the pipe that parallel makes pass build slots through
> does not survive being inherited by everything in the build — zstd's Makefile
> reaches for it across an exec that dropped it, and so does gcc's
> `lto-wrapper`, which every LTO-linked package goes through. The package dies
> with `write jobserver: Bad file descriptor`, which sounds like a damaged tree
> and is not one. A single job needs no pipe, so the script rebuilds that one
> package with one job and carries on; the rest of the build keeps its
> parallelism. Native builds, CI included, never see this.

> **Changing a patch does not trigger a rebuild.** Buildroot applies
> `FunKey/package/*/…patch` once, at extract time, so editing one and
> rebuilding silently keeps the old binary. Force it:
> `tools/build-local.sh FunKey/retrofe-dirclean image update`.

## An unmodified build, with Docker

The container clones the repository itself, so this ignores your working tree
entirely and builds `master` as published:

```bash
curl -O https://raw.githubusercontent.com/krayhons/FunKey-OS-StarFling/master/docker/Dockerfile
docker build --platform linux/amd64 -t starfling .
docker run --platform linux/amd64 --name starfling starfling
docker cp starfling:/home/funkey/FunKey-OS/images ./images
```

> Bind-mounting your tree over the container's (`-v "$PWD":/home/funkey/FunKey-OS`)
> looks like the obvious way to build local changes and is not: buildroot
> installs a cross toolchain, which means hardlinks and filenames differing only
> in case, onto what is a case-insensitive filesystem on macOS. Use
> `tools/build-local.sh`, which builds on a Linux volume instead.

> **`--platform linux/amd64` is not optional on Apple Silicon.** The
> cross-toolchain the build downloads is an x86_64 binary and can only run in an
> x86_64 container. The flag is a no-op on Intel and AMD machines and makes
> Docker Desktop emulate one on an ARM Mac — slower, but it finishes. Without it
> the build dies a few minutes in at `>>> toolchain-external-custom … Configuring`.

Pass `--build-arg FUNKEY_OS_REPO=<url>` and `--build-arg FUNKEY_OS_REF=<branch>`
to build something else; the default is this repository's `master`.

## Natively

Tested on Ubuntu 22.04 and Debian 12 — the package set CI uses. Ubuntu 24.04 and
Debian 13 dropped `python3-distutils`, which buildroot still wants.

```bash
sudo apt install make binutils build-essential gcc g++ patch bzip2 perl cpio \
  unzip rsync file bc wget xxd libncurses5-dev cvs git mercurial liblscp-dev \
  subversion python3 python3-dev python3-distutils python3-setuptools \
  ca-certificates openssh-client expect locales sudo procps

git clone https://github.com/krayhons/FunKey-OS-StarFling.git
cd FunKey-OS-StarFling
make sdk all
```

`make sdk` builds the cross-toolchain and `make all` the OS. `make -s
print-artifacts` prints the three filenames a release publishes; the Makefile is
the only place they are defined.

## What Starling changed in the build

These fix things that were broken in the fork it started from:

- **The build workflow ran on a runner image GitHub retired**, so it could never
  complete — every run sat queued forever. It builds on `ubuntu-22.04`.
- **The Docker build was based on Debian buster**, past end of life and no
  longer served, so `apt-get update` failed outright. It also cloned upstream
  rather than the fork, so it produced an image without Favorites even when run
  from here.
- **A separate workflow validates the container** in about 45 seconds, rather
  than a two-hour OS build that never reads `docker/` at all.
- **Releases are published by hand** (`workflow_dispatch`), never by pushing a
  tag. A tag push is how a build for the wrong console got published once
  already.
