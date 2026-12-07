#!/bin/sh
# aml-kodi-sysfs.sh: o Kodi roda como usuario (grupo video), mas o AMLCodec
# escreve no sysfs do amports/vfm/video como o LibreELEC fazia como root.
# Da escrita ao grupo video so nos arquivos que ele usa, e deixa o amvdecw
# sem tirar a OSD da composicao durante o video (player=N: GUI por cima do VD1).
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
