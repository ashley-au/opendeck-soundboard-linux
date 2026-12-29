"""Original square LCD graphics. The D200X driver centres square art on its wide key."""
import base64
import io
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BG, TILE, WHITE = "#101824", "#172332", "#F5F8FF"
ORANGE, GREEN, AMBER, RED, MUTED = "#FFB76F", "#62DAC0", "#FFD166", "#FF839D", "#ABB9CF"
S = 3

@lru_cache(maxsize=64)
def font(size):
    for name in ("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size*S)
        except OSError:
            pass
    return ImageFont.load_default(size=size*S)

def render(label="", mode="idle", seconds=None, progress=None, detail=""):
    color = {"idle": ORANGE, "playing": GREEN, "starting": GREEN,
             "error": RED, "stopall": RED, "nav": ORANGE}.get(mode, ORANGE)
    if mode == "playing" and seconds is not None and seconds <= 5:
        color = AMBER
    image = Image.new("RGB", (160*S, 160*S), BG)
    d = ImageDraw.Draw(image)
    def rect(b, r, fill, outline=None, width=1):
        d.rounded_rectangle(tuple(int(x*S) for x in b), radius=r*S, fill=fill,
                            outline=outline, width=width*S)
    def line(pts, fill=color, width=4):
        d.line([(int(x*S),int(y*S)) for x,y in pts], fill=fill, width=width*S, joint="curve")
    def center(value, y, size, fill=WHITE, max_width=132):
        value = str(value)[:80]
        f = font(size)
        while d.textlength(value, font=f) > max_width*S and size > 12:
            size -= 1
            f = font(size)
        if d.textlength(value, font=f) > max_width*S:
            while value and d.textlength(value+"…", font=f) > max_width*S:
                value = value[:-1]
            value += "…"
        d.text((80*S, y*S), value, font=f, fill=fill, anchor="mm")
    rect((4,4,155,155),17,TILE,color,3)
    rect((48,11,112,15),2,color)
    if mode in ("idle", "nav"):
        if mode=="nav":
            line([(29,64),(41,64),(48,51),(57,86),(67,37),(77,94),(88,44),(98,76),(108,59),(131,59)],width=4)
            center("SOUNDBOARD",119,19)
        else:
            d.polygon([(57*S,39*S),(57*S,94*S),(110*S,66*S)],fill=color)
            center(label or "AUDIO CLIP",116,20)
            center("PLAY",137,13,MUTED)
    elif mode in ("playing","starting"):
        center(label or "AUDIO CLIP",33,17)
        if seconds is not None:
            center(f"{seconds}s",78,47)
        else:
            center("LOADING" if mode=="starting" else "PLAYING",77,21)
        rect((17,108,143,117),4,"#334457")
        if progress is not None and progress > 0:
            rect((17,108,17+126*min(1,max(0,progress)),117),3,color)
        rect((42,128,53,139),2,color)
        center("STOP",134,14,color)
    elif mode=="stopall":
        rect((55,34,105,84),6,color)
        center("STOP ALL",110,23)
        center(detail or "SOUNDS",135,14,MUTED)
    else:
        center(label or "AUDIO CLIP",36,17)
        center("!",78,42,color)
        center(detail or "ERROR",122,15,color)
    return image.resize((160,160),Image.Resampling.LANCZOS)

def data_url(*args):
    f=io.BytesIO()
    render(*args).save(f,format="PNG",optimize=True)
    return "data:image/png;base64,"+base64.b64encode(f.getvalue()).decode("ascii")

if __name__ == "__main__":
    out=Path(__file__).parent/"assets"
    render("AUDIO CLIP").save(out/"clip.png")
    render(mode="stopall").save(out/"stopall.png")
    render(mode="nav").save(out/"soundboard.png")
