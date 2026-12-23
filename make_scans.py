"""Compile CC0 material scans to Source VTF 7.2 with complete mip chains."""
import argparse
import hashlib
import io
import json
import struct
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).parent
DIR = ROOT / "assets/materials/santa_oliva"


def packed(image, normal=False, cutout=False):
    # Source DXT blocks have no DDS container. Mips are smallest first.
    size = image.width
    assert image.height == size and size & (size-1) == 0
    alpha = image.mode == "RGBA"
    header = bytearray(80)
    header[:4] = b"VTF\0"
    flags = 0x200C if alpha else (0x80 if normal else 0x10)
    struct.pack_into("<IIIHHIHH", header, 4, 7, 2, 80, size, size, flags, 1, 0)
    struct.pack_into("<3f", header, 32, .35, .35, .35)
    struct.pack_into("<fIBiBBH",header,48,1.,15 if alpha else 13,size.bit_length(),-1,0,0,1)
    original = size
    if alpha and cutout:
        coverage = np.mean(np.asarray(image.getchannel("A")) >= 125)
    blocks = []
    while size:
        buf = io.BytesIO()
        # Rebalance each alpha-tested foliage mip from the original box
        # averages. Avoid accumulating the compensation between levels.
        level = image
        if alpha and cutout and size < original:
            a = np.asarray(image.getchannel("A"),dtype=np.float32)
            if size <= 4:
                # A four-pixel block can otherwise quantize every texel
                # below the cutoff. Keep the highest-coverage samples.
                n = max(1, round(coverage*size*size))
                keep = np.argsort(a.ravel(),kind="stable")[-n:]
                mask = np.zeros_like(a,dtype=bool)
                mask.flat[keep] = True
                a = np.where(mask, np.maximum(169,a), np.minimum(89,a))
            else:
                cut = np.quantile(a, 1-coverage)
                gain = min(5.5,126/max(1.,cut))
                a = np.minimum(255,a*gain)
            level = image.copy()
            level.putalpha(Image.fromarray(a.astype(np.uint8)))
        level.resize((max(size,4),)*2).save(buf,"DDS",pixel_format="DXT5" if alpha else "DXT1")
        data = buf.getvalue()[128:]
        assert len(data)==max(1,size//4)**2*(16 if alpha else 8)
        blocks.append(data)
        size //= 2
        if size:
            image = image.resize((size,size),Image.Resampling.BOX)
    return bytes(header)+b"".join(reversed(blocks))


def material(name, base, surface, bump=None, prop=False, extra=""):
    shader = 'VertexLitGeneric' if prop else 'LightmappedGeneric'
    body = f'{shader}\n{{\n "$basetexture" "santa_oliva/{base}"\n "$surfaceprop" "{surface}"\n'
    if bump:
        body += f' "$bumpmap" "santa_oliva/{bump}"\n'
    (DIR / (name+".vmt")).write_text(body+extra+'}\n',encoding="ascii")


def asset(name, array, normal=False):
    rgb = Image.fromarray(np.uint8(np.clip(array,0,255)))
    (DIR/(name+".vtf")).write_bytes(packed(rgb,normal))


LAWN_DETAIL = ' "$detail" "santa_oliva/relleu"\n "$detailscale" "1.713"\n "$detailblendfactor" ".58"\n'


def ground_wear(grass, earth, litter):
    """Match the grass UV phase across the sloping brush boundaries."""
    from generate_map import Survey, UNITS
    survey = Survey(ROOT / "geodatos")
    rng = np.random.default_rng(43392)
    def half(rgb):
        return rgb.reshape(1024, 2, 1024, 2, 3).mean(axis=(1,3)).astype(np.float32)
    def field(n):
        low = Image.fromarray(rng.standard_normal((n,n)).astype(np.float32))
        # Sample a periodic field with a halo so marks can straddle the UV seam.
        pad = Image.fromarray(np.pad(np.asarray(low),2,mode="wrap"))
        width = 1024 + 4096//n
        dim = 2048//n
        return np.asarray(pad.resize((width,width), Image.Resampling.BICUBIC))[dim:dim+1024,dim:dim+1024]
    turf = half(grass)
    dust = half(earth) * [.94,.87,.79]
    leaves = half(litter)
    grit = field(128)*.31 + field(16)*.36
    mix = np.clip(.34+grit,0,.91)[...,None]
    asset("escocell",dust*[.95,.89,.86]*(1-mix) + (leaves*[1.21,.91,.76])*mix)
    material("escocell","escocell","dirt","sorra_n")
    period = 2048*.052/UNITS
    uv = (np.arange(1024,dtype=np.float32)+.5)*period/1024
    for name,(cx,cy),w,h in survey.footprints():
        # Hammer projects U along +X and V along -Y, both relative to world zero.
        x = ((uv-cx+period/2)%period - period/2)[None,:]
        y = ((-uv-cy+period/2)%period - period/2)[:,None]
        r = np.hypot(x/w,y/h)
        if name == "trepig_gronxadors":
            # Two separate sweeps below the seats. Local X follows the crossbar.
            u, v = x*.66913+y*.74314, y*.66913-x*.74314
            dist = np.hypot((np.abs(u)-.667)/.49,v/.90)
        else:
            dist = r*1.35
        rough = field(16)*.095 + field(64)*.081 + field(256)*.073
        path = np.clip((1.17-dist+rough)*2.38,0,1)
        fade = np.clip((.87-r)*5.5,0,1)
        mask = (path*fade)[...,None]
        patch = turf*(1-mask) + dust*mask
        patch += mask*(1-mask)*[32,3,-23]
        asset(name,patch)
        material(name,name,"grass","gespa_n",extra=LAWN_DETAIL)


def build(cache):
    cache.mkdir(parents=True,exist_ok=True)
    records = json.loads((ROOT/'scans.json').read_text(encoding="utf-8-sig"))
    for file,record in records.items():
        p = cache/file
        if not p.exists():
            request = urllib.request.Request(record["url"],headers={"User-Agent":"SantaOlivaGmod/1.0"})
            with urllib.request.urlopen(request,timeout=60) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest()!=record["sha256"]:
                raise ValueError(file)
            p.write_bytes(data)
        assert hashlib.sha256(p.read_bytes()).hexdigest()==record['sha256'], file

    def scan(name, channel="Diffuse", size=None):
        p = next(p for p in records if p.startswith(name+"_"+channel+"_"))
        with Image.open(cache/p) as img:
            image = img.convert("RGB")
            if not size and image.height!=image.width:
                size=1024
            if size:
                image=image.resize((size,size),Image.Resampling.BICUBIC)
            return np.asarray(image,dtype=np.float32)

    def albedo(name):
        rgb=scan(name)
        if any(f.startswith(name+"_AO") for f in records):
            rgb*=.52+.48*scan(name,"AO",len(rgb))/255.
        return rgb

    lawn=albedo("grass_ground")
    litter=albedo("leafy_grass")
    # Keep individual blades, leaf litter and compacted earth visible in the sward.
    low = Image.fromarray(np.uint8(scan("leafy_grass",size=128)))
    detail = litter - np.asarray(low.resize((2048,2048),Image.Resampling.BICUBIC),dtype=np.float32)
    grass = lawn*[.89,1.15,.88]+detail*.68
    asset("grass",grass)
    asset("relleu",128+(litter-litter.mean((0,1)))*.86)
    asset("grass_dry",lawn*[1.20,1.17,1.13])
    sand = albedo("gravelly_sand")*[1.17,1.34,1.49]
    asset("saulo",sand)
    ground_wear(grass,sand,litter)
    stones=albedo("stone_wall")
    asset("masonry",(stones-[162,146,122])*1.31+[133,106,82])
    asset("asphalt",albedo("asphalt_02")*[1.15,1.16,1.21])
    concrete=albedo("concrete_floor_02")
    dust=(concrete-concrete.mean((0,1)))*.41
    asset("court",dust+[175,169,152])
    asset("coping",dust+[185,175,154])
    asset("vial",dust+[168,149,123])
    y,x=np.indices((1024,1024))
    for name,w,h,color in (("llosa",512,256,[177,171,153]),("walk",128,128,[172,166,150]),
                           ("terrace",256,128,[161,146,136])):
        xx=(x+(y//h)*(w//2 if name=="terrace" else 0))%w
        yy=y%h
        j=np.minimum.reduce([xx,yy,w-1-xx,h-1-yy])
        grain=np.sin((x-xx)%1024*.084+(y-yy)*.37)*6
        tint=grain-59*(j<2)-13*(j<4)+13*(j==4)
        asset(name,color+dust+tint[:,:,None])
    for name,src,strength in (("gespa","grass_ground",.64),("pedra","stone_wall",.83),
                              ("sorra","gravelly_sand",.66),("ciment","concrete_floor_02",.57),
                              ("asfalt","asphalt_02",.57)):
        n=scan(src,"nor_dx")/127.5-1
        n[:,:,:2]*=strength
        n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.001)
        asset(name+"_n",n*127.5+127.5,True)
    for name,kind,bump in (("grass","grass","gespa_n"),("grass_dry","grass",None),
                           ("saulo","dirt","sorra_n"),("masonry","rock","pedra_n"),
                           ("asphalt","concrete","asfalt_n"),("court","concrete","ciment_n"),
                           ("coping","concrete",None),("vial","concrete","ciment_n"),
                           ("walk","concrete",None),("terrace","concrete",None),
                           ("llosa","concrete","ciment_n")):
        extra = ''
        if name=="grass":
            extra=LAWN_DETAIL
        material(name,name,kind,bump,extra=extra)
    asset("tree_bark",albedo("bark_platanus")*[1.39,1.46,1.53])
    asset("escorca",albedo("chinese_hackberry_bark")*[1.55,1.62,1.75])
    asset("llisto",albedo("wood_table_worn")*[1.19,1.45,1.94])
    for name in ("escorca","tree_bark","llisto"):
        material(name,name,"wood",prop=True)
    material("prop_wood_dark","llisto","wood",prop=True,extra=' "$color2" "[.80 .76 .77]"\n')


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path,default=ROOT/".scans")
    build(parser.parse_args().cache)
