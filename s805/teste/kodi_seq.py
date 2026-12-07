import socket, json, time, sys
def rpc(m, p):
    s = socket.create_connection(("127.0.0.1", 9090), 5)
    s.sendall(json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}).encode())
    r = s.recv(8000); s.close(); return json.loads(r)
def pos():
    r = rpc("Player.GetProperties", {"playerid": 1, "properties": ["time", "speed"]})["result"]
    t = r["time"]; return round(t["hours"]*3600 + t["minutes"]*60 + t["seconds"] + t["milliseconds"]/1000, 2)
def fr():
    return open("/sys/class/video/frame_rate").read().split("fps")[0].split()[-1]
url = sys.argv[1]
if url != "-": print("open", rpc("Player.Open", {"item": {"file": url}}).get("result"))
time.sleep(12)
a = pos(); time.sleep(5); b = pos(); print("tocando:", a, "->", b, "fps", fr())
print("seek", rpc("Player.Seek", {"playerid": 1, "value": {"time": {"hours": 0, "minutes": 30, "seconds": 0}}}).get("result"))
time.sleep(6)
a = pos(); time.sleep(5); b = pos(); print("apos seek:", a, "->", b, "fps", fr())
print("pausa", rpc("Player.PlayPause", {"playerid": 1, "play": False}).get("result"))
time.sleep(3); a = pos(); time.sleep(3); b = pos(); print("pausado:", a, "->", b)
rpc("Player.PlayPause", {"playerid": 1, "play": True})
time.sleep(4); a = pos(); time.sleep(4); b = pos(); print("retomado:", a, "->", b, "fps", fr())
print("stop", rpc("Player.Stop", {"playerid": 1}).get("result"))
time.sleep(3)
print(open("/sys/class/vfm/map").read().splitlines()[1])
