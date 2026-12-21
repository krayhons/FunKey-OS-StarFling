include $(sort $(wildcard $(BR2_EXTERNAL_FUNKEY_PATH)/package/*/*.mk))

# StarFling boot logo: the kernel's FunKey logo, which the panel shows from
# early in the boot until the frontend draws, is replaced by
# board/funkey/logo/starfling-logo.png. Only the normal kernel uses this
# file; Recovery keeps its own logo.
define STARFLING_LINUX_BOOT_LOGO
	python3 $(BR2_EXTERNAL_FUNKEY_PATH)/../tools/starfling/png-to-logo-ppm.py \
		$(BR2_EXTERNAL_FUNKEY_PATH)/board/funkey/logo/starfling-logo.png \
		$(@D)/drivers/video/logo/logo_funkey_clut224.ppm
endef
LINUX_POST_PATCH_HOOKS += STARFLING_LINUX_BOOT_LOGO
