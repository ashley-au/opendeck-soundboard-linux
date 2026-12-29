"""End-to-end local OpenDeck WebSocket handshake, using a silent simulated player."""
import asyncio,json,os,pathlib,sys,tempfile,unittest
import websockets
ROOT=pathlib.Path(__file__).resolve().parents[1]
class ProtocolTest(unittest.IsolatedAsyncioTestCase):
    async def test_registration_and_key_events(self):
        with tempfile.TemporaryDirectory() as folder:
            root=pathlib.Path(folder)
            (root/"mpv").symlink_to(ROOT/"tests/fake_mpv.py")
            clip=root/"short.wav";clip.touch()
            completion=asyncio.get_running_loop().create_future()
            async def session(ws,*unused):
                try:
                    register=json.loads(await ws.recv())
                    self.assertEqual(register,{"event":"registerPlugin","uuid":"test.sdPlugin"})
                    context="ulanzi-d200x.Soundboard.Keypad.0.0"
                    event={"event":"willAppear","context":context,
                      "action":"com.bluespeedmouse.soundboard.clip","payload":{"settings":{"path":str(clip),"label":"TEST"}}}
                    await ws.send(json.dumps(event))
                    idle=json.loads(await ws.recv())
                    self.assertEqual(idle["event"],"setImage")
                    self.assertEqual(idle["context"],context)
                    event["event"]="keyDown";await ws.send(json.dumps(event))
                    event["event"]="keyUp";await ws.send(json.dumps(event))
                    start=json.loads(await ws.recv())
                    playing=json.loads(await ws.recv())
                    self.assertNotEqual(start["payload"]["image"],playing["payload"]["image"])
                    self.assertNotEqual(idle["payload"]["image"],playing["payload"]["image"])
                    # Close while playing; plugin must terminate its child and exit.
                    await ws.close()
                    completion.set_result(True)
                except Exception as exc:
                    if not completion.done(): completion.set_exception(exc)
            async with websockets.serve(session,"127.0.0.1",0) as server:
                port=server.sockets[0].getsockname()[1]
                env=os.environ.copy();env["PATH"]=str(root)+os.pathsep+env["PATH"]
                proc=await asyncio.create_subprocess_exec(str(ROOT/"launch.sh"),"-port",str(port),
                    "-pluginUUID","test.sdPlugin","-registerEvent","registerPlugin","-info","{}",
                    env=env,stderr=asyncio.subprocess.PIPE)
                try:
                    await asyncio.wait_for(completion,5)
                    await asyncio.wait_for(proc.wait(),4)
                    self.assertEqual(proc.returncode,0,(await proc.stderr.read()).decode())
                finally:
                    if proc.returncode is None:
                        proc.kill();await proc.wait()
if __name__=="__main__":unittest.main()
