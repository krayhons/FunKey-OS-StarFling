include $(sort $(wildcard $(BR2_EXTERNAL_RECOVERY_PATH)/package/*/*.mk))

# StarFling Recovery boot logo: the kernel's FunKey Recovery logo is replaced
# by board/funkey/logo/starfling-recovery-logo.png (240x240, at most 224
# colours; png-to-logo.py checks both). The normal kernel's logo is set in
# FunKey/external.mk.
define STARFLING_LINUX_RECOVERY_LOGO
	python3 $(BR2_EXTERNAL_RECOVERY_PATH)/../tools/starfling/png-to-logo.py ppm \
		$(BR2_EXTERNAL_RECOVERY_PATH)/board/funkey/logo/starfling-recovery-logo.png \
		$(@D)/drivers/video/logo/logo_funkey_recovery_clut224.ppm
endef
LINUX_POST_PATCH_HOOKS += STARFLING_LINUX_RECOVERY_LOGO
