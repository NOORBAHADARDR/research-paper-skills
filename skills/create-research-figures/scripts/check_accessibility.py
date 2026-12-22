#!/usr/bin/env python3
"""Create diagnostic vision simulations of an sRGB plot, plus optional contrast checks."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image, ImageCms, ImageOps

# Full severity endpoints of Machado, Oliveira & Fernandes (2009), doi:10.1109/TVCG.2009.113.
# Apply to linear-light sRGB, clip before encoding. These are approximations for design review.
Y = np.array([.2126,.7152,.0722],dtype=np.float32)
MODELS = {
    'gray':[Y,Y,Y],
    'protan':[[.152286,1.052583,-.204868],[.114503,.786281,.099216],[-.003882,-.048116,1.051998]],
    'deutan':[[.367322,.860646,-.227968],[.280085,.672501,.047413],[-.011820,.042940,.968881]],
    'tritan':[[1.255528,-.076749,-.178779],[-.078411,.930809,.147602],[.004733,.691367,.303900]]
}


def linear(c):
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)


def srgb(c):
    c=np.clip(c,0,1)
    return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)


def rgb(s):
    if not re.fullmatch(r'#[0-9A-Fa-f]{6}',s): raise ValueError('Use #RRGGBB colours.')
    return tuple(bytes.fromhex(s[1:]))


def pair_test(pair,threshold,usage):
    a,b=[linear(np.array(rgb(s))/255) for s in pair]
    upper,lower=sorted([float(c@Y) for c in (a,b)],reverse=True)
    ratio=(upper+.05)/(lower+.05)
    return dict(role=usage,pair=pair,contrast=round(ratio,3),minimum=threshold,
                review=bool(ratio<threshold))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('image',type=Path)
    p.add_argument('directory',type=Path)
    p.add_argument('--background',default='#FFFFFF')
    p.add_argument('--text',nargs=2,action='append',default=[],metavar=('INK','SURFACE'))
    p.add_argument('--graphic',nargs=2,action='append',default=[],metavar=('MARK','ADJACENT'))
    args=p.parse_args()
    try:
        checks=[pair_test(pair,4.5,'text') for pair in args.text]
        checks.extend(pair_test(pair,3,'graphic') for pair in args.graphic)
        bg=rgb(args.background)
        with Image.open(args.image) as orig:
            if orig.mode not in ('RGB','RGBA','P','L','LA') or getattr(orig,'n_frames',1)!=1:
                raise ValueError('Supply one sRGB preview of the plot on its intended background.')
            im=ImageOps.exif_transpose(orig)
            im.thumbnail((1700,1700),Image.Resampling.LANCZOS)
            rgba=im.convert('RGBA')
            if orig.info.get('icc_profile'):
                profile=ImageCms.ImageCmsProfile(BytesIO(orig.info['icc_profile']))
                conv=ImageCms.profileToProfile(rgba.convert('RGB'),profile,ImageCms.createProfile('sRGB'),outputMode='RGB')
                conv.putalpha(rgba.getchannel('A'))
                rgba=conv
            base=Image.new('RGB',rgba.size,bg)
            base.paste(rgba,mask=rgba.getchannel('A'))
        args.directory.mkdir(parents=True,exist_ok=True)
        targets={k:args.directory/(args.image.stem+'-'+k+'.png') for k in MODELS}
        if any(t.exists() for t in targets.values()):
            raise ValueError('Use a fresh destination for the diagnostic images.')
        pixels=linear(np.asarray(base,dtype=np.float32)/255)
        for mode,mat in MODELS.items():
            values=srgb(pixels@np.asarray(mat,dtype=np.float32).T)
            Image.fromarray(np.rint(values*255).astype('uint8')).save(targets[mode])
        print(json.dumps(dict(simulations={k:t.name for k,t in targets.items()},background=args.background,
                              contrast_checks=checks,scope='Only supplied colour pairs tested. Inspect all four previews for merged categories and use redundant cues. No accessibility certification.'),indent=2))
    except (OSError,ValueError,ImageCms.PyCMSError,Image.DecompressionBombError,SyntaxError) as exc:
        p.error(str(exc))


if __name__=='__main__': main()
