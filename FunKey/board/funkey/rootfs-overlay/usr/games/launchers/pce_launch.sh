#!/bin/sh

# SuperGrafx games (.sgx, also zipped) need their own emulator: pce_fast does
# not know the console. All other games stay on pce_fast, which is faster and
# has the existing savestates.
core=mednafen_pce_fast
case "$1" in
    *.[sS][gG][xX])
	core=mednafen_supergrafx
	;;
    *.[zZ][iI][pP])
	unzip -l "$1" 2>/dev/null | grep -qi '\.sgx$' && core=mednafen_supergrafx
	;;
esac

# Launch the process in background, record the PID into a file, wait
# for the process to terminate and erase the recorded PID
picoarch /usr/games/${core}_libretro.so "$1"&
pid record $!
wait $!
pid erase
