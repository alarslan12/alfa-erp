"""Conservative, local scan enhancement. Pillow only; no cloud services."""
from PIL import Image, ImageChops, ImageFilter, ImageOps

def neutral(im, limit=34):
    r,g,b=im.split()
    lo=ImageChops.darker(r,ImageChops.darker(g,b))
    hi=ImageChops.lighter(r,ImageChops.lighter(g,b))
    return ImageChops.subtract(hi,lo).point(lambda v:255 if v<=limit else 0)

def local_background(im):
    # Low-frequency paper illumination; foreground strokes are excluded by dilation.
    gray=ImageOps.grayscale(im)
    scale=max(1, (max(gray.size)+349)//350)
    small=gray.resize((max(1,gray.width//scale),max(1,gray.height//scale)),Image.Resampling.BOX)
    paper=small.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(2.5))
    return gray,paper.resize(gray.size,Image.Resampling.BILINEAR)

def clean_scan(im,strength=1):
    """Normalize subtle illumination and isolated faint speckle, preserve ink/color.
    Strong dark marks, punctuation and binding holes are left for crop/manual review.
    """
    gray,paper=local_background(im)
    contrast=ImageChops.subtract(paper,gray)
    # Light, near-neutral pixels with little foreground contrast. Correct slowly varying paper tone.
    light=gray.point(lambda v:255 if v>=(158 if strength==1 else 136) else 0)
    low_contrast=contrast.point(lambda v:round(255*max(0,1-v/(24 if strength==1 else 33))))
    mask=ImageChops.multiply(ImageChops.multiply(light,low_contrast),neutral(im,42))
    amount=0.76 if strength==1 else 0.9
    whiten=ImageChops.add(im,Image.merge("RGB",(paper.point(lambda v:round((255-v)*amount)),)*3))
    cleaned=Image.composite(whiten,im,mask)
    # Isolated faint dots: median filter only where surrounding paper is bright.
    g=ImageOps.grayscale(cleaned)
    median=g.filter(ImageFilter.MedianFilter(3))
    local=ImageChops.subtract(median,g)
    dots=ImageChops.multiply(g.point(lambda v:255 if 170<=v<=242 else 0),
                            local.point(lambda v:255 if v>12 else 0))
    dots=ImageChops.multiply(dots,median.point(lambda v:255 if v>239 else 0))
    dots=ImageChops.multiply(dots,neutral(cleaned,24))
    # Avoid removing punctuation or isolated strong marks.
    return Image.composite(cleaned.filter(ImageFilter.MedianFilter(3)),cleaned,dots.point(lambda v:v//2))

def smart_text(im,strength=1):
    """Single gentle darken + fractional stroke-weight profile, not hard thresholding."""
    if strength not in (1,2,3):raise ValueError("Geçersiz netleştirme seviyesi")
    g,paper=local_background(im)
    diff=ImageChops.subtract(paper,g)
    ink=ImageChops.multiply(neutral(im,29), diff.point(lambda v: min(255,max(0,(v-9)*7))))
    # Tone curve has small maximum change at Level 1; whites and blacks stable.
    delta=(18,27,39)[strength-1]
    lut=[max(0,round(v-delta*min(1,v/55)*min(1,(255-v)/70))) for v in range(256)]
    dark=Image.composite(im.point(lut*3),im,ink)
    # Fractional 1px stroke thickening, no blanket morphology on colored illustrations.
    grown=dark.filter(ImageFilter.MinFilter(3))
    region=ink.filter(ImageFilter.MaxFilter(3))
    region=ImageChops.multiply(region,neutral(im,32))
    fraction=(0.19,0.28,0.40)[strength-1]
    return Image.composite(grown,dark,region.point(lambda v:round(v*fraction)))

def deskew(im):
    """Estimate small skew on text projection; refuse ambiguous/blank pages."""
    g=ImageOps.grayscale(im);g.thumbnail((900,900))
    if min(g.size)<30:return im
    g=g.crop((g.width//20,g.height//20,g.width-g.width//20,g.height-g.height//20))
    g=g.point(lambda p:255 if p<155 else 0)
    if g.histogram()[255]<100:return im
    def score(a):
        r=g.rotate(a,Image.Resampling.BILINEAR,fillcolor=0)
        rows=list(r.resize((1,r.height),Image.Resampling.BOX).getdata())
        return sum((x-y)**2 for x,y in zip(rows,rows[1:]))
    base=score(0)
    rough=max(range(-5,6),key=score)
    angle=max((rough+j*.25 for j in range(-3,4) if abs(rough+j*.25)<=5),key=score)
    if abs(angle)<.3 or score(angle)<max(100,base*1.16):return im
    # Fit expanded image to original size rather than clipping edge content.
    rotated=im.rotate(angle,Image.Resampling.BICUBIC,expand=True,fillcolor="white")
    return ImageOps.pad(rotated,im.size,method=Image.Resampling.LANCZOS,color="white")
