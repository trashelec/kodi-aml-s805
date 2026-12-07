#!/bin/sh
# aml-kodi-sysfs.sh: Kodi runs as a user (group video), but AMLCodec writes to the
# amports/vfm/video sysfs files as LibreELEC did as root. Give the video group
# write access to just the files it uses, and keep amvdecw from taking the OSD
# out of the composition while video plays (player=N: GUI over VD1).
for f in \
	/sys/class/vfm/map \
	/sys/module/amvdecw/parameters/freerun_mode \
	/sys/class/amstream/vcodec_profile \
	/sys/class/tsync/enable \
	/sys/class/video/axis \
	/sys/class/video/blackout_policy \
	/sys/class/video/disable_video \
	/sys/class/video/freerun_mode \
	/sys/class/video/saturation \
	/sys/class/video/screen_mode \
	/sys/class/video/zoom
do
	[ -e "$f" ] && chgrp video "$f" && chmod g+w "$f"
done
[ -e /sys/module/amvdecw/parameters/player ] && echo N > /sys/module/amvdecw/parameters/player
exit 0
