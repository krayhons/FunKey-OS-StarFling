include $(sort $(wildcard $(BR2_EXTERNAL_FUNKEY_PATH)/package/*/*.mk))

# StarFling boot logo: the kernel's FunKey logo is replaced by
# board/funkey/logo/starfling-logo.png. Only the normal kernel uses this
# file; Recovery keeps its own logo. rcS draws the same image (see
# post-build.sh), since on the fast boot the kernel no longer shows its logo.
define STARFLING_LINUX_BOOT_LOGO
	python3 $(BR2_EXTERNAL_FUNKEY_PATH)/../tools/starfling/png-to-logo.py ppm \
		$(BR2_EXTERNAL_FUNKEY_PATH)/board/funkey/logo/starfling-logo.png \
		$(@D)/drivers/video/logo/logo_funkey_clut224.ppm
endef
LINUX_POST_PATCH_HOOKS += STARFLING_LINUX_BOOT_LOGO
