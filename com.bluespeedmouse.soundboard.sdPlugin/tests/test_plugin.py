import asyncio,base64,io,pathlib,tempfile,unittest,sys,time
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from PIL import Image
from plugin import Board,CLIP,STOP,seconds_left,local_file,settings,picker_arguments,choose_audio
from artwork import render
FAKE=str(pathlib.Path(__file__).with_name("fake_mpv.py"))

class BoardTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=pathlib.Path(self.temp.name)
        self.a=self.root/"long clip.wav";self.a.touch()
        self.b=self.root/"short.mp3";self.b.touch()
        self.invalid=self.root/"invalid.wav";self.invalid.touch()
        self.sent=[]
        async def send(msg): self.sent.append(msg)
        self.board=Board(send,mpv=FAKE)
    async def asyncTearDown(self):
        await self.board.close()
        self.temp.cleanup()
    async def event(self,context,file=None,kind="keyUp",action=CLIP,label=""):
        await self.board.handle({"event":kind,"action":action,"context":context,
            "payload":{"settings":{"path":str(file) if file else "","label":label,"volume":80}}})
    async def until(self,predicate,timeout=4):
        async with asyncio.timeout(timeout):
            while not predicate(): await asyncio.sleep(.025)
    async def test_overlap_countdown_and_switch(self):
        await self.event("dev.Soundboard.Keypad.0.0",self.a,kind="willAppear")
        a="dev.Soundboard.Keypad.0.0"; b="dev.Soundboard.Keypad.1.0"
        await self.event(a,self.a)
        await self.event(b,self.b)
        await self.until(lambda: self.board.players.get(a) and self.board.players[a].display[1] is not None)
        first=self.board.players[a].display[1]
        await self.until(lambda: self.board.players[a].display[1]<first)
        self.assertIn(b,self.board.players)
        await self.event(a,self.a,kind="willDisappear")
        sent_count=len([x for x in self.sent if x["context"]==a])
        await self.until(lambda: b not in self.board.players)
        self.assertEqual(sent_count,len([x for x in self.sent if x["context"]==a]))
        self.assertIn(a,self.board.players)
        await self.event(a,self.a,kind="willAppear")
        self.assertGreater(len([x for x in self.sent if x["context"]==a]),sent_count)
        await self.event(a,self.a)
        await self.until(lambda: not self.board.players)
        self.assertIsNone(self.board.errors.get(a))
    async def test_stop_all(self):
        await self.event("a",self.a)
        await self.event("b",self.a)
        await self.until(lambda: all(c.display[1] is not None for c in self.board.players.values()))
        await self.event("wide",action=STOP,kind="willAppear")
        await self.event("wide",action=STOP)
        await self.until(lambda: not self.board.players,2)
        self.assertFalse(self.board.errors)
    async def test_missing_file_and_player(self):
        await self.event("a",self.root/"missing.wav")
        self.assertEqual(self.board.errors["a"],"FILE MISSING")
        self.board.mpv=None
        with patch("plugin.shutil.which",return_value=None):
            await self.event("a",self.a)
        self.assertEqual(self.board.errors["a"],"INSTALL MPV")
        await self.event("a","https://invalid.example/a.wav")
        self.assertEqual(self.board.errors["a"],"USE FULL PATH")
    async def test_playback_error(self):
        await self.event("a",self.invalid)
        await self.until(lambda: "a" not in self.board.players)
        self.assertEqual(self.board.errors["a"],"PLAY ERROR")
    async def test_update_settings_stops_old_clip(self):
        await self.event("a",self.a)
        await self.until(lambda: self.board.players["a"].display[1] is not None)
        await self.event("a",self.b,kind="didReceiveSettings")
        await self.until(lambda: not self.board.players,2)
        self.assertEqual(self.board.visible["a"][1]["path"],str(self.b))
        self.assertFalse(self.board.errors)
    async def test_png_and_no_duplicate_idle(self):
        await self.event("a",self.a,kind="willAppear")
        n=len(self.sent)
        await self.board.draw("a")
        self.assertEqual(len(self.sent),n)
        image=self.sent[-1]["payload"]["image"]
        self.assertTrue(image.startswith("data:image/png;base64,"))
        self.assertEqual(Image.open(io.BytesIO(base64.b64decode(image.split(",")[1]))).size,(160,160))
    async def test_browse_result_does_not_save_settings(self):
        await self.event("a",self.a,kind="willAppear")
        async def picker(initial):
            self.assertEqual(initial,str(self.a))
            return str(self.b)
        self.board.picker=picker
        msg={"event":"sendToPlugin","action":CLIP,"context":"a",
             "payload":{"type":"browseAudio","requestId":"r1","path":str(self.a)}}
        await self.board.handle(msg)
        await self.until(lambda: self.board.picker_task is None)
        self.assertEqual(self.sent[-1],{"event":"sendToPropertyInspector","context":"a",
            "payload":{"type":"browseResult","requestId":"r1","path":str(self.b)}})
        self.assertEqual(self.board.visible["a"][1]["path"],str(self.a))
        async def cancel(_): return None
        self.board.picker=cancel
        await self.board.handle(msg)
        await self.until(lambda: self.board.picker_task is None)
        self.assertTrue(self.sent[-1]["payload"]["cancelled"])

    async def test_browse_error_and_disappear(self):
        async def missing(_): raise RuntimeError("Install zenity")
        self.board.picker=missing
        msg={"event":"sendToPlugin","action":CLIP,"context":"a",
             "payload":{"type":"browseAudio","requestId":"r2"}}
        await self.board.handle(msg)
        await self.until(lambda: self.board.picker_task is None)
        self.assertEqual(self.sent[-1]["payload"]["error"],"Install zenity")
        started=asyncio.Event()
        async def waiting(_):
            started.set()
            await asyncio.sleep(60)
        self.board.picker=waiting
        await self.board.handle(msg)
        await started.wait()
        task=self.board.picker_task
        await self.board.handle({"event":"propertyInspectorDidDisappear","context":"a"})
        await asyncio.gather(task,return_exceptions=True)
        self.assertIsNone(self.board.picker_task)

    def test_picker_args(self):
        with patch("plugin.shutil.which",side_effect=lambda name: "/usr/bin/zenity" if name=="zenity" else None):
            args=picker_arguments(str(self.a))
        self.assertIn("--filename="+str(self.a),args)
        self.assertTrue(any("*.mp3" in a and "*.FLAC" in a for a in args))
        with patch("plugin.shutil.which",side_effect=lambda name: "/usr/bin/kdialog" if name=="kdialog" else None):
            args=picker_arguments(str(self.a))
        self.assertIn("--getopenfilename",args)
        with patch("plugin.shutil.which",return_value=None):
            with self.assertRaisesRegex(RuntimeError,"Install zenity"):
                picker_arguments("")

    async def test_native_picker_command_and_result(self):
        # Stand-in chooser, returning a path containing a space; no GUI or audio required.
        script=self.root/"chooser"
        script.write_text("#!/usr/bin/env python3\nimport sys\nprint(sys.argv[1])\n")
        script.chmod(0o755)
        with patch("plugin.picker_arguments",return_value=[str(script),str(self.a)]), patch.dict("os.environ",{"DISPLAY":":test"}):
            self.assertEqual(await choose_audio(""),str(self.a))
        script.write_text("#!/usr/bin/env python3\nraise SystemExit(1)\n")
        with patch("plugin.picker_arguments",return_value=[str(script)]), patch.dict("os.environ",{"DISPLAY":":test"}):
            self.assertIsNone(await choose_audio(""))

    async def test_countdown_has_consecutive_seconds_without_duplicate_frames(self):
        samples=[]
        async def send(msg):
            if msg.get("event")=="setImage" and "a" in self.board.players:
                display=self.board.players["a"].display
                if display[0]=="playing" and display[1] is not None:
                    samples.append((time.monotonic(),display[1]))
        self.board.send=send
        await self.event("a",self.a)
        await self.until(lambda: len(samples)>=4,timeout=5)
        values=[n for _,n in samples]
        self.assertEqual(values,[12,11,10,9])
        for (t1,_),(t2,_) in zip(samples,samples[1:]):
            self.assertLess(t2-t1,1.4)
            self.assertGreater(t2-t1,.6)

    def test_remaining(self):
        self.assertEqual(seconds_left(10,2.2),(8,.78))
        self.assertEqual(seconds_left(None,0),(None,None))
        self.assertEqual(seconds_left(float("nan"),0),(None,None))
        self.assertEqual(seconds_left(10,11),(0,0.0))
        self.assertEqual(settings({"volume":200})["volume"],100)
        self.assertEqual(settings({"path":"/tmp/example.wav"})["label"],"example")
        for path in ("https://example.com/x.wav","relative.wav"):
            with self.assertRaises(ValueError):local_file(path)
    def test_artwork(self):
        for mode in ("idle","playing","starting","error","stopall","nav"):
            self.assertEqual(render("Long label",mode,5,.4,"TEST").size,(160,160))
if __name__=="__main__":unittest.main()
