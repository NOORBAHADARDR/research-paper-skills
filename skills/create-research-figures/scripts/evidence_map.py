#!/usr/bin/env python3
"""Make an editable review evidence map from an explicit, complete grid of screening decisions."""
import argparse
import csv
from pathlib import Path
import sys
from xml.sax.saxutils import escape

from interval_plot import LayoutError,check_labels,csv_rows,fit_layout,span,wrap
from svg_labels import label as svg_label

STATUS={'included':'count','none':'0','unreported':'NR','pending':'?','inapplicable':'N/A'}
COLORS={'included':'#D5ECE7','none':'#FFFFFF','unreported':'#F1E5CE','pending':'#EBEAF5','inapplicable':'#EEEEEE'}


def read(path,expected_rows=None,expected_columns=None):
    cells={}
    with path.open(encoding='utf-8-sig',newline='') as f:
        for line_num,d in csv_rows(f,'row,column,status,study_ids'):
            if None in d.values(): raise ValueError(f'Malformed row {line_num}')
            a,b,k,src=[s.strip() for s in d.values()]
            ids=[s.strip() for s in src.split('|')] if src else []
            if not a or not b or k not in STATUS or any(ord(c)<32 for c in a+b):
                raise ValueError(f'Check labels and status on row {line_num}.')
            if bool(ids)!=(k=='included') or '' in ids:
                raise ValueError(f'Only included cells require one or more study IDs. Check row {line_num}.')
            if (a,b) in cells: raise ValueError('Use one explicit decision per cell.')
            if len(ids)!=len(set(ids)):
                print(f'Repeated study ID counted once in row {line_num}.',file=sys.stderr)
            cells[a,b]=k,set(ids)
    rows=list(dict.fromkeys(a for a,b in cells))
    cols=list(dict.fromkeys(b for a,b in cells))
    check_labels(expected_rows,rows,'row')
    check_labels(expected_columns,cols,'column')
    if not cells or len(rows)*len(cols)!=len(cells):
        raise ValueError('Supply the entire grid. Mark an unchecked cell pending.')
    return rows,cols,cells


def build(src,mm,pt,expected_rows=None,expected_columns=None):
    rows,cols,cells=read(src,expected_rows,expected_columns)
    preferred = 85 if len(cols)<=2 else 100 if len(cols)==3 else 121 if len(cols)==4 else 156
    return fit_layout(lambda width: render(rows,cols,cells,width,pt), mm, preferred)


def render(rows,cols,cells,mm,pt):
    if not (45<=mm<=600 and 5<=pt<=20): raise ValueError('Check width and font size.')
    w=mm*72/25.4
    label_w=min(.45*w,max(.26*w,max(span(s,pt) for s in rows)+12))
    cw=(w-label_w-2)/len(cols)
    if cw<pt*3: raise LayoutError('Use a wider placement or split columns.')
    gap=1.33*pt
    heads=[wrap(s,cw-7,pt) for s in cols]
    top=(max(map(len,heads))+1)*gap
    out=[]
    def label(x,y,s,bold=False,pos='middle'):
        weight='bold' if bold else 'normal'
        out.append(f'<text x="{x:.2f}" y="{y:.2f}" fill="#172D36" font-size="{pt:g}" font-weight="{weight}" text-anchor="{pos}">{svg_label(s,pt)}</text>')
    out.append('<g id="column-headings">')
    for i,lines in enumerate(heads):
        for j,s in enumerate(lines):label(label_w+cw*(i+.5),top-gap*(len(lines)-j-.22),s,True)
    out.append('</g>')
    y=top
    desc=[]
    unique=set()
    for r,row in enumerate(rows,1):
        out.append(f'<g id="row-{r}">')
        names=wrap(row,label_w-10,pt)
        ht=max((len(names)+1)*gap,min(cw*.55,3.5*gap))
        for j,s in enumerate(names):
            label(2,y+ht*.5+pt*.32+(j-(len(names)-1)*.5)*gap,s,False,'start')
        for i,col in enumerate(cols):
            status,ids=cells[row,col]
            unique.update(ids)
            val=str(len(ids)) if ids else STATUS[status]
            if span(val,pt)+6>cw: raise LayoutError('Widen the figure to fit cell values.')
            x=label_w+i*cw
            out.append(f'<g id="cell-{r}-{i+1}">')
            out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{cw:.2f}" height="{ht:.2f}" fill="{COLORS[status]}" stroke="#5B7179" stroke-width=".6"/>')
            label(x+.5*cw,y+.5*ht+.32*pt,val,True)
            out.append('</g>')
            noun='study' if len(ids)==1 else 'studies'
            desc.append(f'{row}, {col} has {len(ids)} linked {noun}' if ids else f'{row}, {col} ({status})')
        out.append('</g>')
        y+=ht
    y+=.8*gap
    out.append('<g id="legend">')
    names={'none':'0 = none eligible','unreported':'NR = unreported','pending':'? = unchecked','inapplicable':'N/A = inapplicable'}
    legend=[names[k] for k in names if k in {v[0] for v in cells.values()}]
    for s in wrap('Each count represents distinct studies in that cell.',w-8,pt):
        y+=gap
        label(2,y,s,False,'start')
    across=2 if all(span(s,pt)<w/2-6 for s in legend) else 1
    for j,s in enumerate(legend):
        if j%across==0: y+=gap
        for n,t in enumerate(wrap(s,w/across-6,pt)):
            if n: y+=gap
            label(2+(j%across)*w/across,y,t,False,'start')
    h=y+pt
    if h*mm/w > 230:
        print('Tall map. Check the available height with the caption. Consider splitting rows across aligned panels.',file=sys.stderr)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{mm:g}mm" height="{h*mm/w:.5f}mm" viewBox="0 0 {w:.5f} {h:.5f}" data-min-pt="{pt:g}" role="img" aria-labelledby="t d">',
         '<title id="t">Evidence by category</title><desc id="d">'+escape('. '.join(desc))+'</desc>',
         '<rect width="100%" height="100%" fill="white"/><g font-family="Arial, Helvetica, sans-serif">']
    return '\n'.join(svg+out+['</g></g></svg>','']), len(unique)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--width-mm',type=float,help='Fixed print width in mm. Default adapts to columns and labels.')
    p.add_argument('--font-pt',type=float,default=9)
    p.add_argument('--expected-row',action='append',type=str.strip,
                   help='Repeat for each row in the extraction plan.')
    p.add_argument('--expected-column',action='append',type=str.strip,
                   help='Repeat for each column in the extraction plan.')
    args=p.parse_args()
    try:
        if args.output.suffix.lower()!='.svg' or args.output.resolve()==args.source.resolve():
            raise ValueError('Use a separate SVG output file.')
        svg,n=build(args.source,args.width_mm,args.font_pt,args.expected_row,args.expected_column)
        args.output.write_text(svg,encoding='utf-8')
        print(f'{n} distinct IDs across included cells. Verify study linkage before interpreting counts.')
    except (ValueError,OSError,csv.Error) as exc: p.error(str(exc))


if __name__=='__main__': main()
