# ~/.bashrc: executed by bash(1) for non-login shells.

# Note: PS1 and umask are already set in /etc/profile. You should not
# need this unless you want different defaults for root.
# PS1='${debian_chroot:+($debian_chroot)}\h:\w\$ '
# umask 022

# You may uncomment the following lines if you want `ls' to be colorized:
export TERM=xterm
export LS_OPTIONS='--color=auto'
#eval "`dircolors`"
alias ls='ls $LS_OPTIONS'
alias ll='ls $LS_OPTIONS -l'
alias l='ls $LS_OPTIONS -lA'
#
# Some more alias to avoid making mistakes:
# alias rm='rm -i'
# alias cp='cp -i'
# alias mv='mv -i'

# Alias functions for compatibility
volume_get() {
    volume get "$@"
}

volume_set() {
    volume set "$@"
}

brightness_get() {
    brightness get "$@"
}

brightness_set() {
    brightness set "$@"
}

notif_set() {
    notif set "$@"
}

start_audio_amp() {
    audio_amp "$@"
}

cancel_sched_powerdown() {
    powerdown handle
}

source /usr/local/lib/bootmark
bootmark "profile start"

# Relocate HOME into the r/w partition
# (each mkdir is a fork of several ms on the boot path; only run it when the
# directory is missing)
export HOME=/mnt/FunKey
[ -d "${HOME}" ] || mkdir -p "${HOME}"
export GMENU2X_HOME="$HOME/.gmenu2x"
[ -d "${GMENU2X_HOME}" ] || mkdir -p "${GMENU2X_HOME}"
export RETROFE_HOME="$HOME/.retrofe"
[ -d "${RETROFE_HOME}/layouts" ] || mkdir -p "${RETROFE_HOME}/layouts"

# Resize the console to the terminal dimensions
resize() {
    if [[ -t 0 && $# -eq 0 ]]; then
        local IFS='[;' escape geometry x y
        echo -ne '\e7\e[r\e[999;999H\e[6n\e8'
        read -sd R escape geometry
        x=${geometry##*;} y=${geometry%%;*}
        if [[ ${COLUMNS} -eq ${x} && ${LINES} -eq ${y} ]]; then
            echo "${TERM} ${x}x${y}"
        else
            echo "${COLUMNS}x${LINES} -> ${x}x${y}"
            stty cols ${x} rows ${y}
        fi
    else
        print 'Usage: resize'
    fi
}

# Saved volume: restored by /usr/local/sbin/starfling-audio-init

# Restore saved brightness
echo "Restore saved brightness"
source /usr/local/lib/bootenv
bootenv_get brightness
case "${BOOTENV_VALUE}" in
    [0-9]|[1-9][0-9]|100)
	# What "brightness set" does with a value that is already saved,
	# without its three scripts and fw_printenv runs (~50 ms)
	echo $(( (BOOTENV_VALUE + 10) / 10 )) > /sys/class/backlight/backlight/brightness
	;;
    *)
	brightness set $(brightness get) >/dev/null 2>&1
	;;
esac
bootmark "volume and brightness restored"

# Start Assembly tests (blocking process)
# They do nothing unless the variable is 1; do not start them to find out
if ! bootenv_get assembly_tests || [ "x${BOOTENV_VALUE}" = "x1" ]; then
    bootenv_clear
    assembly_tests >/dev/null 2>&1
fi
bootenv_clear
bootmark "assembly_tests done"

# Restart saved application/game if any
instant_play load
bootmark "instant_play load done"

# Start frontend
echo "Start frontend"
frontend init >/dev/null 2>&1 &
