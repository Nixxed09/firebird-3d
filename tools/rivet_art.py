"""RIVET title package, score strip, club badges, broadcast stills and vertical layout."""
from functools import lru_cache
from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

INK = "#09131E"
BONE = "#FFF5DC"
ORANGE = "#FF5727"
ICE = "#7AE1FE"
PALE = "#A6BCCD"
COLORS = dict(foundry=ORANGE, spire="#AF9EFF", lantern="#FFD157", fuse="#FF7998",
              atlas="#8FE1A1", vector="#CDF256", crown=ICE)
BASE = Path("C:/Windows/Fonts")
SANS, DISPLAY, MONO = "bahnschrift.ttf", "impact.ttf", "consolab.ttf"


@lru_cache(None)
def font(size, face):
    return ImageFont.truetype(str(BASE / face), int(size))


def text(d, at, value, size, fill=BONE, face=DISPLAY, anchor="lm", width=None):
    f = font(size, face)
    v = str(value)
    if width and f.getlength(v) > width:
        f = font(max(10, int(size*width/f.getlength(v))), face)
    d.text(at, v, font=f, fill=fill, anchor=anchor)


def poly(d, coords, fill):
    d.polygon(coords, fill)


def mark(d, x, y, u, c=ORANGE):
    # The two cut rails and the leg of a forward-leaning R.
    for pts in [[(18,0),(85,0),(99,17),(92,43),(68,57),(91,90),(58,90),
                 (32,48),(62,38),(66,24),(13,24)],
                [(11,34),(35,34),(23,90),(0,90)]]:
        poly(d, [(x+a*u/100,y+b*u/100) for a,b in pts], c)


def badge(d, x, y, w, club):
    c = COLORS[club]
    points = {
        "crown":[(0,20),(29,44),(50,7),(71,44),(100,20),(85,90),(15,90)],
        "foundry":[(0,10),(100,10),(84,39),(48,39),(43,51),(80,51),(65,73),(38,73),(13,98),(26,39)],
        "spire":[(8,93),(50,0),(92,93),(50,63)],
        "atlas":[(0,78),(24,30),(39,47),(63,6),(100,78),(66,61),(43,90)],
        "vector":[(0,10),(32,10),(48,53),(70,10),(100,10),(48,98)],
        "lantern":[(50,0),(91,43),(50,99),(9,43)],
        "fuse":[(50,0),(92,0),(57,41),(90,41),(16,100),(38,56),(10,56)]}
    poly(d, [(x+a*w/100,y+b*w/100) for a,b in points[club]], c)
    if club=="lantern":
        d.ellipse((x+.37*w,y+.32*w,x+.63*w,y+.58*w),fill=INK)


@lru_cache(None)
def background(w=1280, h=720):
    y,x = np.mgrid[0:h,0:w].astype(np.float32)
    g = np.exp(-((x/w-.82)**2+(y/h-.1)**2)*4)
    noise = np.random.default_rng(92).normal(0,1.8,(h,w))
    rgb = np.stack([8+10*g,16+24*g,26+32*g],axis=2)+noise[:,:,None]
    return Image.fromarray(rgb.clip(0,255).astype("uint8"))


def base(t, w=1280, h=720):
    a = background(w,h).copy()
    d = ImageDraw.Draw(a)
    for x in range(-400,w+600,48):
        x += int(t*26)%48
        d.line((x,0,x-int(h*.42),h),fill="#203040")
    for y in (48,h-48):
        d.line((44,y,w-44,y),fill="#394D5B")
        for x in range(46,w-44,32):
            d.line((x,y-3,x,y+3),fill="#64829A")
    return a


def bug(d, club, score, tag="QUALIFIER", x=20, y=14, rival="crown"):
    d.rectangle((x,y,x+236,y+116),fill=INK)
    d.rectangle((x,y,x+236,y+28),fill=BONE)
    mark(d,x+7,y+5,21,INK)
    text(d,(x+36,y+15),"RIVET  /  "+tag,16,INK,MONO)
    for i,team in enumerate([club,rival]):
        yy = y+29+44*i
        d.rectangle((x, yy, x+5, yy+43),fill=COLORS[team])
        badge(d,x+16,yy+8,27,team)
        text(d,(x+54,yy+21),team.upper(),25)
        d.rectangle((x+192,yy,x+236,yy+43),fill=COLORS[team])
        text(d,(x+214,yy+21),score[i],31,INK,DISPLAY,"mm")


def lockup(d,x,y,u):
    mark(d,x,y,u)
    text(d,(x+u*1.1,y+.35*u),"RIVET",int(.86*u))
    text(d,(x+u*1.13,y+.87*u),"A G E N T   L E A G U E",int(.16*u),ICE,MONO)


def bars(d, t, x, y, steps, color):
    for i in range(steps):
        shift = round(math.sin(t*4 + i*.45)*6)
        a=x+17*i
        poly(d,[(a,y+shift),(a+10,y+shift),(a-7,y+37+shift),(a-17,y+37+shift)],color)


def ease(t):
    return 1-(1-min(1,max(0,t)))**4


def studio(s, i, rows):
    t = i/30
    k = s["kind"]
    slide = int((1-ease(t*2.25))*190)
    club = s["club"]
    a = base(t)
    d = ImageDraw.Draw(a)
    if k in ("ident","outro"):
        for j in range(3):
            x = 942+160*j+int(21*t)
            poly(d,[(x,0),(x+106,0),(x-210,720),(x-316,720)],["#1C3544","#2A4756",ORANGE][j])
        text(d,(90,170),"F I R E B I R D    /    M A T C H D A Y",22,ICE,MONO)
        lockup(d,90-slide,233,237)
        text(d,(94,559),"TWIN YARDS     /     OPEN QUALIFIERS" if k=="ident" else s.get("label") or "WHO GETS YOUR VOTE?",32)
        bars(d,t,97,599,18,ORANGE)
    elif k=="desk":
        lockup(d,62,90,73)
        text(d,(1214,119),"QUALIFYING TABLE" if len(rows)==6 else "RESULTS SO FAR",61,BONE,DISPLAY,"rm")
        for x,label in [(76,"POS"),(196,"CLUB"),(520,"STYLE"),(894,"TAGS"),(1054,"DIFF"),(1160,"PTS")]:
            text(d,(x,202),label,19,PALE,MONO)
        for j,r in enumerate(rows):
            x = int((1-ease(t*3-j*.16))*120)
            y = 253+j*63
            c = r["club"]
            d.rectangle((60+x,y-27,1219+x,y+27),fill="#20394B" if j==0 else "#122436")
            d.rectangle((60+x,y-27,68+x,y+27),fill=COLORS[c])
            badge(d,145+x,y-19,38,c)
            for pos,value in [(89,r["rank"]),(196,c.upper()),(520,r["style"].upper()),
                              (894,f'{r["tags"]} - {r["against"]}'),(1054,f'{r["tags"]-r["against"]:+}'),(1162,r["points"])]:
                text(d,(x+pos,y),value,30,ICE if pos==1162 else PALE if pos==520 else BONE,
                     MONO if pos==520 else DISPLAY)
        text(d,(63,641),"3 PTS PER WIN    /    TIES BY DIFFERENCE, THEN TAGS FOR",18,PALE,MONO)
    elif k=="spot":
        text(d,(70,107),"RIVET   /   HOUSE SPOT",22,ICE,MONO)
        text(d,(68-slide,246),"PICK YOUR CLUB",130,BONE,DISPLAY,"lm",1135)
        for j,c in enumerate(COLORS):
            if c=="crown": continue
            x = 80+193*j
            y = 384+int((1-ease(t*3-j*.18))*70)
            badge(d,x+18,y,110,c)
            text(d,(x+74,y+164),c.upper(),30,COLORS[c],DISPLAY,"mm")
        text(d,(71,629),"FIREBIRD    /    SIX PLAY STYLES    /    ONE HOUSE CHAMPION",20,PALE,MONO)
    else:
        text(d,(640,120),"R I V E T    /    F I R E B I R D     +     T W I N   Y A R D S",20,ICE,MONO,"mm")
        for j,c in enumerate([club,s.get("rival","crown")]):
            x=315+650*j+(slide if j else -slide)
            badge(d,x-95,178,190,c)
            text(d,(x,429),c.upper(),90,COLORS[c],DISPLAY,"mm",480)
            style=s["style"].upper()+" AGENT" if j==0 else s.get("opposition","CHAMPION AI")
            text(d,(x,521),style,24,BONE,MONO,"mm")
        text(d,(640,342),"VS",65,BONE,DISPLAY,"mm")
        text(d,(640,624),"FIRST TO 3 TAGS",34,BONE,DISPLAY,"mm")
    return a


def portrait(a, s, score, t, caption):
    b = base(t,720,1280)
    d = ImageDraw.Draw(b)
    lockup(d,43,87,78)
    text(d,(674,123),"FIREBIRD",39,ICE,DISPLAY,"rm")
    if s["source"]:
        # Keep the reticle centred and replace the cropped score with the actual tags.
        b.paste(ImageOps.fit(a,(720,655)),(0,268))
        d.rectangle((0,198,720,267),fill=INK)
        for j,c in enumerate((s["club"],"crown")):
            x = 32+j*372
            badge(d,x,213,40,c)
            text(d,(x+51,234),c.upper(),32,COLORS[c])
            text(d,(x+271,234),score[j],42)
        text(d,(360,235),"//",29,ORANGE,DISPLAY,"mm")
        d.rectangle((0,918,720,926),fill=ORANGE)
        text(d,(36,964),s["label"],23,ICE,MONO)
        if "freeze" in s:
            text(d,(682,964),"14 HP",32,ORANGE,DISPLAY,"rm")
            if 40 <= round(t*30) < 40+s["pause"]:
                label = "SIXGUN   -40" if t*30 < 40+s["pause"]*.5 else "FIST   -35"
                d.rectangle((30,298,258,351),fill=INK)
                text(d,(47,324),label,35,BONE)
    else:
        b.paste(a.resize((720,405),Image.Resampling.LANCZOS),(0,355))
    text(d,(360,1070),caption,43,BONE,DISPLAY,"mm",610)
    text(d,(360,1180),"R I V E T   /   A G E N T   L E A G U E",19,PALE,MONO,"mm")
    return b


def brand(folder, hero, club, hook):
    a=base(0)
    a.paste(ImageOps.fit(hero.crop((55,55,845,480)),(820,720),centering=(.02,.5)),(460,0))
    d=ImageDraw.Draw(a)
    poly(d,[(0,0),(655,0),(446,720),(0,720)],INK)
    poly(d,[(655,0),(669,0),(460,720),(446,720)],ORANGE)
    lockup(d,55,65,95)
    text(d,(48,302),hook,168,BONE,DISPLAY,"lm",525)
    text(d,(50,472),"CLUTCH?" if hook.endswith("HP") else "DECIDER",118,ORANGE,DISPLAY,"lm",464)
    text(d,(55,622),club.upper()+"  /  CROWN",35,ICE,MONO,"lm",348)
    a.save(folder/"thumbnail.jpg",quality=96)
    a=Image.new("RGB",(800,800),INK)
    mark(ImageDraw.Draw(a),127,149,553)
    a.save(folder/"avatar.png")
    a=base(0,2560,1440)
    d=ImageDraw.Draw(a)
    lockup(d,693,560,295)
    bars(d,0,1786,592,10,ORANGE)
    text(d,(1790,776),"FIREBIRD",46,ICE,DISPLAY,"mm")
    a.save(folder/"banner.png")
