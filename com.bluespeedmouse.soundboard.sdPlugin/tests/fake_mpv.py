#!/usr/bin/env python3
"""Silent mpv IPC test double. Never decodes or plays audio."""
import json,sys,socket,time
fd=int(next(a.split("fd://")[1] for a in sys.argv if a.startswith("--input-ipc-client=")))
sock=socket.socket(fileno=fd)
sock.settimeout(.05)
start=time.monotonic()
duration=2.4 if "short" in sys.argv[-1] else 12.0
if "invalid" in sys.argv[-1]:
    sys.exit(2)
buffer=b''
try:
    while time.monotonic()-start<duration:
        try: data=sock.recv(65536)
        except socket.timeout: continue
        if not data: break
        buffer+=data
        while b'\n' in buffer:
            line,buffer=buffer.split(b'\n',1)
            q=json.loads(line)
            name=q['command'][1]
            value=duration if name=="duration" else time.monotonic()-start
            sock.sendall((json.dumps({"request_id":q['request_id'],"error":"success","data":value})+"\n").encode())
finally:
    sock.close()
