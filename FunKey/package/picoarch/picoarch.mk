################################################################################
#
# picoarch
#
################################################################################

PICOARCH_VERSION = 0fe4612edb5ff6fcb4c7c8760289f60a94fb85da
PICOARCH_SITE_METHOD = git
PICOARCH_SITE = https://github.com/DrUm78/picoarch.git
PICOARCH_LICENSE = GPL-2+, LGPL-2.1+, MAME
PICOARCH_LICENSE_FILES = LICENSE

PICOARCH_DEPENDENCIES = sdl sdl_image sdl_ttf fonts-droid

PICOARCH_SDL_CFLAGS += $(shell $(STAGING_DIR)/usr/bin/sdl-config --cflags)
PICOARCH_SDL_LIBS   += $(shell $(STAGING_DIR)/usr/bin/sdl-config --libs)

PICOARCH_CFLAGS += $(PICOARCH_SDL_CFLAGS)
PICOARCH_CFLAGS += -DFUNKEY_S -Ofast -DNDEBUG  -D_LARGEFILE_SOURCE -D_LARGEFILE64_SOURCE -D_FILE_OFFSET_BITS=64
PICOARCH_CFLAGS += -Wall -fdata-sections -ffunction-sections -flto
PICOARCH_CFLAGS += -I./ -I./libretro-common/include/

PICOARCH_GIT_REVISION ?= $(shell echo $(PICOARCH_VERSION) | cut -c1-7)
PICOARCH_CFLAGS += -DREVISION=\"$(PICOARCH_GIT_REVISION)\"

PICOARCH_LIBS += $(PICOARCH_SDL_LIBS)
PICOARCH_LIBS += -lc -ldl -lgcc -lm -lSDL -lasound -lpng -lz -Wl,--gc-sections -flto -lSDL_image -lSDL_ttf

# The emulator cores. Every launcher in the rootfs overlay runs picoarch
# against one of these by absolute path -- gb_launch.sh is
#
#     picoarch /usr/games/gambatte_libretro.so "$1"
#
# and there are thirteen more like it. Nothing in this tree built or installed
# them, so every image ever produced from this repository has shipped without
# a single core: picoarch starts, cannot load the core, and exits, which on
# the console is a black screen and an immediate return to the launcher. The
# files were never in the repository either -- *.so has been in .gitignore
# since before the fork -- so the official images must have been built where
# they happened to exist on disk.
#
# picoarch's own Makefile knows how to build them ("cores: $(SOFILES)"), but
# its CORES list is 29: everything it supports. Build the fourteen the
# launchers here actually name. The other fifteen are emulators nothing on
# this image can reach, and each one is a clone and a cross-compile.
PICOARCH_CORES = \
	fake-08 \
	fbalpha2012 \
	fceumm \
	gambatte \
	gpsp \
	mame2000 \
	mednafen_lynx \
	mednafen_ngp \
	mednafen_pce_fast \
	mednafen_supergrafx \
	mednafen_wswan \
	pcsx_rearmed \
	picodrive \
	pokemini \
	snes9x2005

# The commit each core is built at. picoarch clones a core's newest commit
# otherwise, so two builds of the same StarFling commit could hold different
# emulators, and no before/after comparison or bug report could name what it
# ran. To update a core, change its line here, in a commit of its own, and
# test it on the console. picoarch patch 0010 fetches exactly this commit.
PICOARCH_CORE_REVISIONS = \
	fake-08_REVISION=814991a2571ad3970e386cef48f3b148aa1c27b9 \
	fbalpha2012_REVISION=0ce31536bef3162fe7e69ff5f555334ec4913cef \
	fceumm_REVISION=fb919fb6fa881aaa6279b765d480220579e5c606 \
	gambatte_REVISION=c29be25df4e65241cb91830f138e2ef93a4cbdbd \
	gpsp_REVISION=6d362f608b1ea758062c8a0720f921946229ecf6 \
	mame2000_REVISION=181b42e5da0d2f0c7a2e59244f23633ed594de2e \
	mednafen_lynx_REVISION=fcdefcfb3c11d6d2e71be076a5d3df2e88ab73ed \
	mednafen_ngp_REVISION=a50d5ac288a81f2104ddf43195a4efdd15c72227 \
	mednafen_pce_fast_REVISION=2e08e70fdb558ad865b738d48ffab5b03c4716e7 \
	mednafen_supergrafx_REVISION=9c11dcd213a79d57d2c86313971631af801f2cdc \
	mednafen_wswan_REVISION=4b01295838ea89e3f1355bbe4cb5cf98aa6108cd \
	pcsx_rearmed_REVISION=e18c57469424764a191275868fa292da5899cb42 \
	picodrive_REVISION=dbdec263599e9aed2a845899ee7e2c32ee74ef0c \
	pokemini_REVISION=132111b76343559860532a1ccc094f93f1ed5650 \
	snes9x2005_REVISION=a79dfe9047e7fec58808aefe48ad2bf499c7af11

# A core without a revision would silently go back to its newest commit.
PICOARCH_UNPINNED_CORES = $(foreach c,$(PICOARCH_CORES),$(if \
	$(filter $(c)_REVISION=%,$(PICOARCH_CORE_REVISIONS)),,$(c)))
ifneq ($(strip $(PICOARCH_UNPINNED_CORES)),)
$(error picoarch: no revision for core(s) $(PICOARCH_UNPINNED_CORES))
endif

# picoarch carries two patches per core: 1000-trimui-build.patch, which adds a
# trimui branch to the core's own Makefile, and an optional 0001-* tweak
# against the core's libretro.cpp. funkey-s builds cores as
# unix-armv7-hardfloat-neon, so the trimui ones are inert here and matter only
# in that they apply.
#
# Two of the 0001-* tweaks do not apply to the pinned commits: gambatte's adds
# an extra LCD ghosting mode, mednafen_pce_fast's adds a frameskip interval.
# Drop those two rather than pin the cores to whatever older commit last
# accepted them. Each is one optional knob; to restore one, rebase it.
define PICOARCH_DROP_STALE_CORE_PATCHES
	rm -f $(@D)/patches/gambatte/0001-ghosting-fastest.patch
	rm -f $(@D)/patches/mednafen_pce_fast/0001-frameskip-interval.patch
endef
PICOARCH_POST_EXTRACT_HOOKS += PICOARCH_DROP_STALE_CORE_PATCHES

define PICOARCH_BUILD_CMDS
	(cd $(@D); \
	make picoarch platform=funkey-s \
	CROSS_COMPILE=$(TARGET_CROSS) \
	CFLAGS='$(PICOARCH_CFLAGS)' \
	LDFLAGS='$(PICOARCH_LIBS)' \
	SDL_INCLUDES='$(PICOARCH_SDL_CFLAGS)' \
	SDL_LIBS='$(PICOARCH_SDL_LIBS)' \
	)
	# Deliberately without CFLAGS/LDFLAGS: those are picoarch's own, they name
	# SDL, and a variable set on the command line reaches every sub-make --
	# which here means every core's build, each of which sets its own.
	#
	# CXX has to be given even though CROSS_COMPILE is: make has a built-in
	# CXX = g++, the core Makefiles only set it with ?=, and a built-in
	# counts as defined. Without it the C sources compile for ARM, the C++
	# sources compile for the host, and the link fails on "file in wrong
	# format" after everything has already been built.
	#
	# PROCS is the -j picoarch hands each core's own make, and it is -j4 by
	# default. -j1 here is not a tuning preference, and neither is moving the
	# parallelism up to the cores as a whole.
	#
	# A make's -j decides what it puts in MAKEFLAGS for everything it runs,
	# and there are three cases, only one of which works here:
	#
	#   no -j       inherits the parent's --jobserver-auth and uses it. But
	#               make closes the job server pipe for every recipe line
	#               that is not itself a make, and picoarch's line invoking
	#               a core is such a line. The core's make takes tokens from
	#               a pipe that is not there and dies part-way through
	#               compiling: "write jobserver: Bad file descriptor".
	#
	#   -j4         resets job server mode -- a fresh job server of its own,
	#               so nothing broken is inherited and the core compiles.
	#               But it advertises that job server in MAKEFLAGS to
	#               everything it runs, gcc included, and closes the pipe
	#               for the link. gcc 10's lto-wrapper takes the
	#               advertisement at face value without checking the pipe,
	#               parallelises the LTO link by running make on it, and
	#               that make dies the same way:
	#
	#                   make: *** write jobserver: Bad file descriptor.  Stop.
	#                   lto-wrapper: fatal error: make returned 2 exit status
	#                   ld: error: lto-wrapper failed
	#
	#               picodrive links with -flto and fails exactly this way,
	#               every time.
	#
	#   -j1         resets job server mode, like any explicit -j, so nothing
	#               is inherited -- and creates no job server, so nothing is
	#               advertised. lto-wrapper finds none and does the LTO link
	#               in one process.
	#
	# So each core builds single-job and the parallelism moves to the cores
	# themselves: fourteen independent cores at a time rather than four files
	# of one core, which is the better shape anyway. gcc 11 learned to check
	# the pipe before believing in it; a toolchain new enough for that could
	# have PROCS back.
	(cd $(@D); \
	make cores -j$(PARALLEL_JOBS) platform=funkey-s \
	CORES='$(PICOARCH_CORES)' \
	$(PICOARCH_CORE_REVISIONS) \
	PROCS=-j1 \
	CROSS_COMPILE=$(TARGET_CROSS) \
	CC=$(TARGET_CROSS)gcc \
	CXX=$(TARGET_CROSS)g++ \
	)
endef

PICOARCH_GIT_SUBMODULES = YES

define PICOARCH_INSTALL_TARGET_CMDS
	$(INSTALL) -d -m 0755 $(TARGET_DIR)/usr/games
	$(INSTALL) -m 0755 $(@D)/picoarch $(TARGET_DIR)/usr/games/
	# Named rather than globbed, so a core that failed to build fails the
	# install too instead of quietly leaving one system dead on the console.
	#
	# fake-08 is renamed on the way in: picoarch names the built file after
	# the core, and the core is called fake-08, but pico8_launch.sh runs
	# /usr/games/fake08_libretro.so.
	for core in $(PICOARCH_CORES); do \
		dst="$${core}_libretro.so"; \
		if [ "$${core}" = fake-08 ]; then dst=fake08_libretro.so; fi; \
		$(INSTALL) -m 0755 "$(@D)/$${core}_libretro.so" \
			"$(TARGET_DIR)/usr/games/$${dst}" || exit 1; \
	done
endef

define PICOARCH_CREATE_OPK
	$(INSTALL) -d -m 0755 $(TARGET_DIR)/usr/local/share/OPKs/Libretro
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/picoarch $(TARGET_DIR)/usr/local/share/OPKs/Libretro/picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/gb_gbc $(TARGET_DIR)/usr/local/share/OPKs/Libretro/gb_gbc_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/gba $(TARGET_DIR)/usr/local/share/OPKs/Libretro/gba_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/lynx $(TARGET_DIR)/usr/local/share/OPKs/Libretro/lynx_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/megadrive $(TARGET_DIR)/usr/local/share/OPKs/Libretro/megadrive_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/nes $(TARGET_DIR)/usr/local/share/OPKs/Libretro/nes_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/ngp $(TARGET_DIR)/usr/local/share/OPKs/Libretro/ngp_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/pce $(TARGET_DIR)/usr/local/share/OPKs/Libretro/pce_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/ps1 $(TARGET_DIR)/usr/local/share/OPKs/Libretro/ps1_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/snes $(TARGET_DIR)/usr/local/share/OPKs/Libretro/snes_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/wonderswan $(TARGET_DIR)/usr/local/share/OPKs/Libretro/wonderswan_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/fba2012 $(TARGET_DIR)/usr/local/share/OPKs/Libretro/fba2012_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/mame2000 $(TARGET_DIR)/usr/local/share/OPKs/Libretro/mame2000_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/pico8 $(TARGET_DIR)/usr/local/share/OPKs/Libretro/pico8_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/pokemini $(TARGET_DIR)/usr/local/share/OPKs/Libretro/pokemini_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/prboom $(TARGET_DIR)/usr/local/share/OPKs/Libretro/prboom_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/tyrquake $(TARGET_DIR)/usr/local/share/OPKs/Libretro/tyrquake_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/vitaquake2 $(TARGET_DIR)/usr/local/share/OPKs/Libretro/vitaquake2_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
	$(HOST_DIR)/usr/bin/mksquashfs $(PICOARCH_PKGDIR)/opk/ecwolf $(TARGET_DIR)/usr/local/share/OPKs/Libretro/ecwolf_picoarch_funkey-s.opk -all-root -noappend -no-exports -no-xattrs
endef
PICOARCH_POST_INSTALL_TARGET_HOOKS += PICOARCH_CREATE_OPK

$(eval $(generic-package))
