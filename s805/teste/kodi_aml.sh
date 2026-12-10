#!/bin/sh
# Kodi com AMLCodec (libamcodec -> amstream -> amlvideo -> VD1): toca URL e mede
U=${1:?uso: kodi_aml.sh URL_DO_VIDEO [segundos]}
T=${2:-25}
echo N > /sys/module/amvdecw/parameters/player   # OSD continua na composicao (GUI por cima)
rm -f /home/tv/.kodi/temp/kodi.log
systemctl stop kodi-teste 2>/dev/null; systemctl reset-failed kodi-teste 2>/dev/null
systemd-run --unit=kodi-teste --collect -p LimitCORE=infinity /usr/local/sbin/tela-cheia kodi >/dev/null 2>&1
for i in $(seq 1 60); do nc -z 127.0.0.1 9090 2>/dev/null && break; sleep 1; done
sleep 3
python3 - "$U" <<'PY'
import socket,json,sys
s=socket.create_connection(("127.0.0.1",9090),5)
s.sendall(json.dumps({"jsonrpc":"2.0","id":1,"method":"Player.Open","params":{"item":{"file":sys.argv[1]}}}).encode()); print(s.recv(300))
PY
sleep "$T"
echo "temp $(( $(cat /sys/class/thermal/thermal_zone0/temp)/1000 ))C"; top -b -n1 | sed -n "3p;8,11p"
cat /sys/class/vfm/map 2>/dev/null | head -3
grep -iE "AMLCodec|Amlogic|amcodec|RendererAML|Creating video codec|Creating .*renderer|error" /home/tv/.kodi/temp/kodi.log | grep -v "AMLCodec::GetPicture\|DequeueBuffer" | tail -25 | cut -c1-190
echo "GetPicture no log: $(grep -c 'GetPicture' /home/tv/.kodi/temp/kodi.log)"
