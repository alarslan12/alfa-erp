"""Original application mark; independent from the QR-page branding."""
from pathlib import Path
from PIL import Image, ImageDraw
here = Path(__file__).resolve().parent
def render(size):
    k=4
    im=Image.new("RGBA",(size*k,size*k))
    d=ImageDraw.Draw(im)
    s=size*k/256
    def pt(p): return tuple(round(x*s) for x in p)
    d.rounded_rectangle(pt((8,8,248,248)),radius=round(48*s),fill="#1763A5",outline="#86B9E7",width=max(1,round(3*s)))
    # Folded sheet + stylized A, clear silhouette at small icon sizes.
    d.polygon([pt(p) for p in [(67,45),(155,45),(191,81),(191,210),(67,210)]],fill="#FFFFFF")
    d.polygon([pt(p) for p in [(155,45),(155,82),(191,82)]],fill="#B8DCF5")
    d.polygon([pt(p) for p in [(91,169),(119,99),(137,99),(165,169),(145,169),(139,152),(117,152),(111,169)]],fill="#17395C")
    d.polygon([pt(p) for p in [(122,137),(134,137),(128,119)]],fill="#FFFFFF")
    d.rounded_rectangle(pt((94,185,164,194)),radius=max(1,round(4*s)),fill="#1763A5")
    return im.resize((size,size),Image.Resampling.LANCZOS)
render(256).save(here/"alfa-mark.png")
render(256).save(here/"alfa.ico",sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
