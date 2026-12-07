import socket, json, time, sys
def rpc(m, p):
    s = socket.create_connection(("127.0.0.1", 9090), 5)
    s.sendall(json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": p}).encode())
    r = s.recv(4000); s.close(); return json.loads(r)
def pos():
    r = rpc("Player.GetProperties", {"playerid": 1, "properties": ["time", "speed"]})["result"]
    t = r["time"]; return t["hours"]*3600 + t["minutes"]*60 + t["seconds"] + t["milliseconds"]/1000, r["speed"]
a = pos(); time.sleep(5); b = pos()
print("pos", a, "->", b, "avanco em 5 s:", round(b[0]-a[0], 2))
def fc():
    try: return int(open("/sys/class/video/frame_count").read().split()[-1])
    except Exception as e: return str(e)
print("ativo:", rpc("Player.GetActivePlayers", {})["result"])
