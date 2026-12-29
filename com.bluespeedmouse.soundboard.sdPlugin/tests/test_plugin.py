import asyncio,base64,io,pathlib,tempfile,unittest,sys
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from PIL import Image
from plugin import Board,CLIP,STOP,seconds_left,local_file,settings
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
