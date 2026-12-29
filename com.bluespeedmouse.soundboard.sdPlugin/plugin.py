"""Linux OpenDeck soundboard; local audio only, one mpv process per action context."""
import argparse
import asyncio
import contextlib
import json
import logging
import math
import os
from pathlib import Path
import shutil
import signal
import socket
from dataclasses import dataclass, field

import websockets
from artwork import data_url

CLIP = "com.bluespeedmouse.soundboard.clip"
STOP = "com.bluespeedmouse.soundboard.stopall"
TYPES = {".wav", ".mp3", ".flac", ".ogg", ".oga", ".opus", ".m4a", ".aac", ".aiff", ".aif", ".wma", ".mka", ".alac"}
LOG = logging.getLogger("soundboard")
POLL_INTERVAL = 0.20  # Sample actual mpv position frequently; render once per second.


def settings(raw):
    raw = raw if isinstance(raw, dict) else {}
    path = raw.get("path", "")
    label = raw.get("label", "")
    path = path.strip() if isinstance(path, str) else ""
    label = label.strip() if isinstance(label, str) else ""
    try:
        volume = max(0, min(100, int(raw.get("volume", 100))))
    except (TypeError, ValueError, OverflowError):
        volume = 100
    return {"path": path, "label": label or (Path(path).stem if path else "AUDIO CLIP"), "volume": volume}

def local_file(path):
    if not path:
        raise ValueError("SET FILE")
    p = Path(path).expanduser()
    if not p.is_absolute():
        raise ValueError("USE FULL PATH")
    if p.suffix.lower() not in TYPES:
        raise ValueError("AUDIO FORMAT")
    if not p.is_file():
        raise ValueError("FILE MISSING")
    return p.resolve(strict=True)

def picker_arguments(initial):
    """Select a native Linux chooser and start near the current audio path."""
    try:
        current = Path(initial).expanduser() if isinstance(initial, str) and initial else None
    except (OSError, RuntimeError, ValueError):
        current = None
    home = Path.home()
    folder = next((p for p in (home/"Music"/"Soundboard", home/"Music", home) if p.is_dir()), home)
    start = str(folder) + os.sep
    if current is not None and current.is_absolute():
        if current.is_file():
            start = str(current)
        elif current.is_dir():
            start = str(current) + os.sep
        elif current.parent.is_dir():
            start = str(current.parent) + os.sep
    patterns = " ".join("*"+ext for ext in sorted(TYPES | {x.upper() for x in TYPES}))
    if zenity := shutil.which("zenity"):
        return [zenity, "--file-selection", "--title=Select local audio file",
                "--filename="+start, "--file-filter=Audio files | "+patterns,
                "--file-filter=All files | *"]
    if kdialog := shutil.which("kdialog"):
        return [kdialog, "--title", "Select local audio file", "--getopenfilename",
                start, "Audio files ("+patterns+");;All files (*)"]
    raise RuntimeError("Install zenity (sudo dnf install zenity) or kdialog, or type a path manually.")

async def choose_audio(initial):
    """Return a selected local path, or None on cancel. Never change settings here."""
    args = picker_arguments(initial)
    if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise RuntimeError("No graphical desktop session is available. Enter the path manually.")
    proc = await asyncio.create_subprocess_exec(*args, stdin=asyncio.subprocess.DEVNULL,
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
    try:
        stdout,_ = await proc.communicate()
    except asyncio.CancelledError:
        if proc.returncode is None:
            with contextlib.suppress(ProcessLookupError): proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(),timeout=1)
            except asyncio.TimeoutError:
                with contextlib.suppress(ProcessLookupError): proc.kill()
                await proc.wait()
        raise
    if proc.returncode == 1:
        return None
    if proc.returncode != 0:
        raise RuntimeError("Could not open the native file chooser. Enter the path manually.")
    path = os.fsdecode(stdout).rstrip("\r\n")
    if not path:
        return None
    local_file(path)    # reject unsupported extensions, URLs, missing paths, and directories
    return path

def seconds_left(duration, position):
    if (isinstance(duration,(int,float)) and isinstance(position,(int,float))
            and math.isfinite(duration) and math.isfinite(position) and duration > 0):
        left=max(0.0,duration-position)
        return math.ceil(left), round(min(1.0,left/duration),2)
    return None,None

@dataclass
class Clip:
    config: dict
    stop: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task | None = None
    writer: asyncio.StreamWriter | None = None
    display: tuple = ("starting", None, None, "")

    def request_stop(self):
        self.stop.set()
        if self.writer is not None:
            self.writer.close()  # Closing the inherited IPC socket makes mpv quit.

class IPC:
    """A private inherited socketpair; mpv exits automatically when we close it."""
    def __init__(self, reader, writer):
        self.reader, self.writer, self.seq = reader, writer, 0

    async def get(self, name):
        self.seq += 1
        seq = self.seq
        self.writer.write((json.dumps({"command":["get_property",name],"request_id":seq})+"\n").encode())
        await self.writer.drain()
        async def response():
            while True:
                line = await self.reader.readline()
                if not line:
                    raise EOFError("mpv exited")
                msg = json.loads(line)
                if msg.get("request_id") == seq:
                    return msg.get("data") if msg.get("error")=="success" else None
        return await asyncio.wait_for(response(), timeout=0.75)

class Board:
    def __init__(self, send, mpv=None, picker=choose_audio):
        self.send = send
        self.mpv = mpv
        self.picker = picker
        self.picker_task = None
        self.picker_context = None
        self.visible = {}
        self.players = {}
        self.errors = {}
        self.last = {}

    async def draw(self, context):
        item = self.visible.get(context)
        if not item:
            return
        action, config = item
        if action == STOP:
            n = sum(not c.stop.is_set() for c in self.players.values())
            args = ("","stopall",None,None,f"{n} PLAYING" if n else "SOUNDS")
        elif context in self.errors:
            args=(config["label"],"error",None,None,self.errors[context])
        elif context in self.players:
            args=(config["label"],*self.players[context].display)
        else:
            args=(config["label"],"idle",None,None,"")
        if self.last.get(context)==args:
            return
        self.last[context]=args
        await self.send({"event":"setImage","context":context,"payload":{"image":data_url(*args),"target":0}})

    async def redraw_stop(self):
        for context,(action,_) in list(self.visible.items()):
            if action==STOP:
                await self.draw(context)

    async def show_error(self, context, message):
        self.errors[context]=message
        await self.draw(context)

    async def browse_result(self, context, request_id, **result):
        await self.send({"event":"sendToPropertyInspector","context":context,
                         "payload":{"type":"browseResult","requestId":request_id,**result}})

    async def browse(self, context, request_id, initial):
        try:
            path = await self.picker(initial)
            if path is None:
                await self.browse_result(context,request_id,cancelled=True)
            else:
                await self.browse_result(context,request_id,path=path)
        except asyncio.CancelledError:
            raise
        except (ValueError,OSError,RuntimeError) as exc:
            await self.browse_result(context,request_id,error=str(exc))
        finally:
            if self.picker_task is asyncio.current_task():
                self.picker_task = None
                self.picker_context = None

    async def handle(self, event):
        kind, context, action = event.get("event"),event.get("context"),event.get("action")
        if not isinstance(context,str):
            return
        if kind in ("propertyInspectorDidDisappear","willDisappear"):
            if self.picker_context == context and self.picker_task:
                self.picker_task.cancel()
            if kind == "propertyInspectorDidDisappear":
                return
        if kind=="willDisappear":
            self.visible.pop(context,None)
            self.last.pop(context,None)
            self.errors.pop(context,None)
            return
        if action not in (CLIP,STOP):
            return
        payload=event.get("payload") or {}
        if kind == "sendToPlugin" and action == CLIP and payload.get("type") == "browseAudio":
            request_id = payload.get("requestId")
            if not isinstance(request_id,str) or len(request_id)>100:
                return
            if self.picker_task is not None and not self.picker_task.done():
                await self.browse_result(context,request_id,error="A file chooser is already open.")
                return
            self.picker_context = context
            self.picker_task = asyncio.create_task(self.browse(context,request_id,payload.get("path","")))
            return
        config=settings(payload.get("settings",{}))
        if kind in ("willAppear","didReceiveSettings","keyUp"):
            old=self.players.get(context)
            if old and old.config!=config:
                old.request_stop()
            self.visible[context]=(action,config)
            if kind!="keyUp":
                self.errors.pop(context,None)
                self.last.pop(context,None)
                await self.draw(context)
                return
        if kind!="keyUp":
            return
        if action==STOP:
            await self.stop_all()
            return
        self.errors.pop(context,None)
        old=self.players.get(context)
        if old:
            old.request_stop()
            await self.redraw_stop()
            return
        try:
            path=local_file(config["path"])
        except (ValueError,OSError,RuntimeError) as exc:
            await self.show_error(context,str(exc) if isinstance(exc,ValueError) else "FILE ERROR")
            return
        executable=self.mpv or shutil.which("mpv")
        if not executable:
            await self.show_error(context,"INSTALL MPV")
            return
        clip=Clip(config)
        self.players[context]=clip
        clip.task=asyncio.create_task(self.play(context,clip,path,executable))
        await self.draw(context)
        await self.redraw_stop()

    async def play(self, context, clip, path, executable):
        proc=writer=parent=child=None
        error=None
        try:
            if clip.stop.is_set():
                return
            parent,child=socket.socketpair()
            fd=child.fileno()
            # No shell, no user config/scripts, no URL/playlist references or cover-art window.
            proc=await asyncio.create_subprocess_exec(
                executable,"--no-config","--no-video","--audio-display=no","--no-terminal",
                "--ytdl=no","--access-references=no","--autoload-files=no","--idle=no",
                f"--volume={clip.config['volume']}",f"--input-ipc-client=fd://{fd}",
                "--",str(path),pass_fds=(fd,),stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.DEVNULL)
            child.close()
            child=None
            reader,writer=await asyncio.open_connection(sock=parent)
            parent=None
            clip.writer=writer
            ipc=IPC(reader,writer)
            loop = asyncio.get_running_loop()
            last_valid_at = None
            while not clip.stop.is_set() and proc.returncode is None:
                started = loop.time()
                try:
                    duration=await ipc.get("duration")
                    position=await ipc.get("time-pos")
                    remaining,fraction=seconds_left(duration,position)
                    if remaining is not None:
                        last_valid_at = loop.time()
                    # Poll actual playback position at 5 Hz, but change the LCD only
                    # when the integer seconds change. The bar changes with the number.
                    # This avoids fractional-progress frames flooding device drivers.
                    if clip.display[:2] != ("playing",remaining):
                        clip.display=("playing",remaining,fraction,"")
                        await self.draw(context)
                except asyncio.TimeoutError:
                    # Preserve a recent valid sample during transient IPC delay, then
                    # show PLAYING instead of inventing a timer.
                    if last_valid_at is None or loop.time()-last_valid_at > 2:
                        clip.display=("playing",None,None,"")
                        await self.draw(context)
                except (EOFError,ConnectionError):
                    break
                try:
                    await asyncio.wait_for(clip.stop.wait(),timeout=max(.01,POLL_INTERVAL-(loop.time()-started)))
                except asyncio.TimeoutError:
                    pass
            if not clip.stop.is_set():
                # Wait briefly for mpv to publish its natural exit status.
                try:
                    await asyncio.wait_for(proc.wait(),timeout=1)
                except asyncio.TimeoutError:
                    error="PLAYER LOST"
                else:
                    if proc.returncode!=0:
                        error="PLAY ERROR"
        except asyncio.CancelledError:
            clip.request_stop()
            raise
        except Exception:
            LOG.exception("Playback failed")
            error="PLAY ERROR"
        finally:
            if child is not None: child.close()
            if parent is not None: parent.close()
            if writer is not None:
                writer.close()
                with contextlib.suppress(Exception):
                    await writer.wait_closed()
            if proc is not None and proc.returncode is None:
                try:
                    await asyncio.wait_for(proc.wait(),timeout=0.4)
                except asyncio.TimeoutError:
                    with contextlib.suppress(ProcessLookupError): proc.terminate()
                    try:
                        await asyncio.wait_for(proc.wait(),timeout=0.7)
                    except asyncio.TimeoutError:
                        with contextlib.suppress(ProcessLookupError): proc.kill()
                        await proc.wait()
            if self.players.get(context) is clip:
                self.players.pop(context,None)
                if error and not clip.stop.is_set(): self.errors[context]=error
                await self.draw(context)
                await self.redraw_stop()

    async def stop_all(self):
        for clip in list(self.players.values()):
            clip.request_stop()
        await self.redraw_stop()

    async def close(self):
        self.visible.clear()
        self.last.clear()
        if self.picker_task is not None:
            self.picker_task.cancel()
            await asyncio.gather(self.picker_task,return_exceptions=True)
        await self.stop_all()
        tasks=[clip.task for clip in self.players.values() if clip.task]
        if tasks:
            await asyncio.gather(*tasks,return_exceptions=True)

async def run(args):
    async with websockets.connect(f"ws://127.0.0.1:{args.port}",max_size=2**22) as ws:
        async def send(event):
            try:
                await ws.send(json.dumps(event,separators=(",",":")))
            except websockets.exceptions.ConnectionClosed:
                pass
        board=Board(send)
        await send({"event":args.registerEvent,"uuid":args.pluginUUID})
        LOG.info("Registered soundboard")
        loop=asyncio.get_running_loop()
        shutdown=asyncio.Event()
        for sig in (signal.SIGTERM,signal.SIGINT):
            loop.add_signal_handler(sig,shutdown.set)
        async def receive():
            async for raw in ws:
                try:
                    await board.handle(json.loads(raw))
                except (ValueError,TypeError,KeyError):
                    LOG.exception("Invalid event")
        receiver=asyncio.create_task(receive())
        stopper=asyncio.create_task(shutdown.wait())
        try:
            done,_=await asyncio.wait((receiver,stopper),return_when=asyncio.FIRST_COMPLETED)
            if receiver in done:
                await receiver
        finally:
            receiver.cancel()
            stopper.cancel()
            await asyncio.gather(receiver,stopper,return_exceptions=True)
            await board.close()

if __name__=="__main__":
    logging.basicConfig(level=logging.INFO,format="%(levelname)s %(name)s: %(message)s")
    parser=argparse.ArgumentParser()
    parser.add_argument("-port",type=int,required=True)
    parser.add_argument("-pluginUUID",required=True)
    parser.add_argument("-registerEvent",required=True)
    parser.add_argument("-info")
    args,_=parser.parse_known_args()
    try:
        asyncio.run(run(args))
    except (OSError,websockets.exceptions.WebSocketException):
        LOG.exception("OpenDeck connection failed")
