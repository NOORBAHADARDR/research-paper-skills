#!/usr/bin/env python3
"""Report placed resolution for rasters or main-body DOCX pictures and check Word proportions."""
import argparse
import hashlib
import io
import json
from math import isfinite
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from PIL import Image

NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
}


def numeric(text):
    n=float(text)
    if not isfinite(n) or n<=0:
        raise argparse.ArgumentTypeError('Use a positive finite value.')
    return n


def inspect_pixels(blob, placement=None, minimum=None, check_ratio=True):
    # Metadata access can decode a PNG and consume the verifier's stream.
    with Image.open(io.BytesIO(blob)) as probe:
        probe.verify()
    with Image.open(io.BytesIO(blob)) as im:
        w,h=im.size
        info=dict(format=im.format, pixels=[w,h], mode=im.mode, bytes=len(blob),
                  sha256=hashlib.sha256(blob).hexdigest(), icc_profile=bool(im.info.get('icc_profile')),
                  alpha='A' in im.getbands() or 'transparency' in im.info,
                  tagged_dpi=[round(float(v),2) for v in im.info.get('dpi',())] or None)
        if im.getexif().get(274,1) in (5,6,7,8):
            w,h=h,w
            info['orientation_swaps_axes']=True
    flags=[]
    if placement:
        width,height=placement
        measured_height=height is not None
        if not measured_height:
            height=width*h/w
        if not (width>0 and height>0):
            raise ValueError('Invalid placed dimensions')
        info['placed_mm']=[round(width,3),round(height,3)]
        if check_ratio:
            px=w*25.4/width
            py=h*25.4/height
            info['effective_ppi']=[round(px,2),round(py,2)]
            if minimum and min(px,py)+1e-6 < minimum:
                flags.append('Below requested resolution at placed size')
            if measured_height:
                # Compare width/height to the oriented pixel grid. Using px/py
                # reverses the comparison and shifts the 1% review threshold.
                source=w/h
                placed=width/height
                change=round(100*(placed/source-1),4) or 0.0
                matching_height=round(width/source,3)
                info.update(source_aspect_ratio=round(source,6), placed_aspect_ratio=round(placed,6),
                            aspect_change_pct=change, proportional_height_mm=matching_height)
                if abs(change)>1:
                    flags.append(f'Check aspect ratio against the source. The width-to-height ratio changed '
                                 f'by {change:+g}%. The proportional height at this width is {matching_height} mm')
        else:
            flags.append('Check crop, rotation, or grouping manually. Verify the picture fill. Resolution not inferred')
    return info,flags


def inspect_docx(path,minimum,thresholds=None):
    rows=[]
    seen={}
    with ZipFile(path) as doc:
        root=ET.fromstring(doc.read('word/document.xml'))
        rels={}
        if 'word/_rels/document.xml.rels' in doc.namelist():
            for edge in ET.fromstring(doc.read('word/_rels/document.xml.rels')):
                if edge.get('TargetMode')=='External' or not edge.get('Type','').endswith('/image'):
                    continue
                filename=posixpath.normpath(posixpath.join('word',unquote(edge.get('Target','')))).lstrip('/')
                if filename.startswith('word/media/'):
                    rels[edge.get('Id')]=filename
        for i,dr in enumerate(root.findall('.//w:drawing',NS),1):
            row={'drawing':i,'review':[]}
            rows.append(row)
            props=dr.find('.//wp:docPr',NS)
            row['has_alt_text']=bool(props is not None and props.get('descr','').strip())
            if not row['has_alt_text']:
                row['review'].append('Check missing description or decorative status')
            elif re.fullmatch(r'(?:(?:image|fig(?:ure)?|picture|chart|graphic|photo|diagram|plot)[ ._#-]*\d*|(?:\S+\.)?(?:png|tiff?|jpe?g|svg))',props.get('descr').strip(),re.I):
                row['review'].append('Generic description. Check the comparison, units, uncertainty and missing values')
            dims=dr.find('.//wp:extent',NS)
            if any(t.get(flag,'').lower() in ('1','true','on')
                   for t in dr.findall('.//a:xfrm',NS) for flag in ('flipH','flipV')):
                row['review'].append('Check for mirroring in Word against the approved source')
            images=dr.findall('.//a:blip',NS)
            if len(images)!=1 or dims is None or dr.find('.//{*}svgBlip') is not None:
                row['review'].append('Inspect vector, chart, or composite manually')
                continue
            rid=images[0].get('{'+NS['r']+'}embed')
            filename=rels.get(rid)
            if not filename or filename.lower().endswith(('.emf','.wmf','.svg')):
                row['review'].append('No supported embedded raster. External links were not opened')
                continue
            # A crop or offset fill changes the portion of the frame occupied
            # by the source pixels. A tile can place the same image many times.
            rects=dr.findall('.//a:srcRect',NS)+dr.findall('.//a:fillRect',NS)
            normal=not any(v not in ('0','0%') for rect in rects for v in rect.attrib.values())
            normal=normal and dr.find('.//a:tile',NS) is None
            normal=normal and not any(e.get('rot','0')!='0' for e in dr.findall('.//a:xfrm',NS))
            normal=normal and dr.find('.//{*}grpSp') is None and dr.find('.//{*}wgp') is None
            try:
                size=[int(dims.get(k,'0'))/36000 for k in ('cx','cy')]
                limit=thresholds.get(i,minimum) if thresholds else minimum
                data,flags=inspect_pixels(doc.read(filename),size,limit,normal)
                row.update(data)
                row['review'].extend(flags)
                first=seen.setdefault(data['sha256'],i)
                if first!=i:
                    row['review'].append(f'Same embedded file bytes as drawing {first}. Confirm intended reuse and check the rendered placements')
            except (OSError,KeyError,ValueError,SyntaxError,Image.DecompressionBombError) as err:
                row['review'].append(f'Check embedded file manually ({type(err).__name__})')
    return rows


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--width-mm',type=numeric,help='Intended width of a standalone raster in mm')
    ap.add_argument('--min-ppi',type=numeric,help='Threshold from the applicable artwork requirements')
    args=ap.parse_args()
    try:
        if args.file.suffix.lower()=='.docx':
            if args.width_mm:
                ap.error('Word images use their stored dimensions. Omit --width-mm.')
            rows=inspect_docx(args.file,args.min_ppi)
            scope='Main-body DrawingML objects only. An empty list does not establish that a document has no graphics.'
        else:
            if args.min_ppi and not args.width_mm:
                ap.error('Provide --width-mm to check a standalone raster against a resolution requirement.')
            placement=(args.width_mm,None) if args.width_mm else None
            record,flags=inspect_pixels(args.file.read_bytes(),placement,args.min_ppi)
            rows=[dict(record,review=flags)]
            scope='Standalone raster, first frame. Inspect the rendered image for detail and legibility.'
        print(json.dumps(dict(scope=scope,minimum_ppi=args.min_ppi,items=rows),indent=2))
    except (OSError,KeyError,ValueError,SyntaxError,ET.ParseError,BadZipFile,Image.DecompressionBombError) as err:
        ap.error(str(err))


if __name__=='__main__':
    main()
