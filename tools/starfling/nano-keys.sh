#!/bin/sh
# Press the RG Nano's buttons from the PC, over adb.
#
#   tools/starfling/nano-keys.sh KEY...
#
# KEY is a button name (A B X Y L R START MENU SELECT UP DOWN LEFT RIGHT), a
# letter fkgpiod maps a button to (see /etc/fkgpiod.conf), or wNNN to wait
# NNN ms. Each press is written to fkgpiod's fifo, which delivers it to the
# running program as if the button had been pressed; 300 ms pass between
# keys so menus can draw. Works only while an SDL program owns the console
# (the menu or a game), as fkgpiod's own uinput keyboard does.
#
# After plorpOS tools/nanokey.c (MIT, (c) 2026 Eric Reinsmidt and (c) 2026
# Thwonp), which writes input events instead; the fifo needs no build.
set -e
ADB=${ADB:-/mnt/c/platform-tools/adb.exe}

[ $# -gt 0 ] || { sed -n '4,11p' "$0"; exit 2; }

cmd=""
for k in "$@"; do
    case "$k" in
	w[0-9]*) cmd="$cmd sleep $(awk "BEGIN{print ${k#w}/1000}");"; continue ;;
	A|a) c=A ;; B|b) c=B ;; X|x) c=X ;; Y|y) c=Y ;;
	L|l) c=M ;; R|r) c=N ;; START|start|s) c=S ;; MENU|menu|q) c=Q ;;
	SELECT|select|FN|fn|k) c=K ;; UP|up|u) c=U ;; DOWN|down|d) c=D ;;
	LEFT|left) c=L ;; RIGHT|right) c=R ;;
	[A-Z]) c=$k ;;
	*) echo "unknown key: $k" >&2; exit 2 ;;
    esac
    cmd="$cmd echo 'KEYPRESS KEY_$c' > /tmp/fkgpiod.fifo; sleep 0.3;"
done
exec "$ADB" shell "$cmd"
