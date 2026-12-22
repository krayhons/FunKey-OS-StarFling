#!/bin/sh

# Add local path to init scripts
sed -i '3iexport PATH=/sbin:/usr/sbin:/bin:/usr/bin:/usr/local/sbin:/usr/local/bin' ${TARGET_DIR}/etc/init.d/rcK
sed -i '3iexport PATH=/sbin:/usr/sbin:/bin:/usr/bin:/usr/local/sbin:/usr/local/bin' ${TARGET_DIR}/etc/init.d/rcS

# Remove log daemon init scripts since they are loaded from inittab
rm -f ${TARGET_DIR}/etc/init.d/S01syslogd ${TARGET_DIR}/etc/init.d/S02klogd

# Remove dhcp lib dir and link to /tmp
rm -rf ${TARGET_DIR}/var/lib/dhcp/
ln -s /tmp ${TARGET_DIR}/var/lib/dhcp

# Remove dhcpcd dir and link to /tmp
rm -rf ${TARGET_DIR}/var/db/dhcpcd/
ln -s /tmp ${TARGET_DIR}/var/db/dhcpcd

# Redirect drobear keys to /tmp
rm -rf ${TARGET_DIR}/etc/dropbear
ln -s /tmp ${TARGET_DIR}/etc/dropbear

# Change dropbear init sequence
mv ${TARGET_DIR}/etc/init.d/S50dropbear ${TARGET_DIR}/etc/init.d/S42dropbear

# StarFling boot logos as framebuffer images (see
# tools/starfling/png-to-logo.py): the default, and one for each theme with
# its own in board/funkey/logo/themes/<theme>.png. rcS draws boot-logo.rgb565,
# a symlink that starfling-boot-logo keeps on the chosen theme's image; it
# starts out on the default theme's.
LOGO_SRC=${BR2_EXTERNAL_FUNKEY_PATH}/board/funkey/logo
LOGO_DST=${TARGET_DIR}/usr/share/starfling
rm -rf "${LOGO_DST}/boot-logos"
mkdir -p "${LOGO_DST}/boot-logos"
png_to_fb() {
    python3 "${BR2_EXTERNAL_FUNKEY_PATH}/../tools/starfling/png-to-logo.py" fb \
	"${1}" "${LOGO_DST}/boot-logos/${2}.rgb565" || exit 1
}
png_to_fb "${LOGO_SRC}/starfling-logo.png" default
for png in "${LOGO_SRC}"/themes/*.png; do
    png_to_fb "${png}" "$(basename "${png}" .png)"
done
read -r theme < "${TARGET_DIR}/usr/games/layout.conf"
[ -f "${LOGO_DST}/boot-logos/${theme}.rgb565" ] || theme=default
ln -sfn "boot-logos/${theme}.rgb565" "${LOGO_DST}/boot-logo.rgb565" || exit 1
