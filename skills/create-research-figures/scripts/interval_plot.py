#!/usr/bin/env python3
"""Plot supplied estimates and limits in an editable, print-sized SVG. No fitting or pooling."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from math import isfinite, log
from pathlib import Path
import re
import sys
import unicodedata
from xml.sax.saxutils import escape
from svg_labels import label as svg_label


class LayoutError(ValueError):
    """A wider layout may resolve this without changing the evidence or type."""


def fit_layout(draw, requested, preferred):
    """Respect an explicit print width. Otherwise widen only as needed."""
    if requested is not None:
        return draw(requested)
    for mm in (85, 100, 121):
        if mm < preferred:
            continue
        try:
            return draw(mm)
        except LayoutError:
            continue
    return draw(156)


def csv_rows(src, header):
    """Require one record per line so a stray quote cannot absorb a later row."""
    reader = csv.DictReader(src, strict=True)
    try:
        if reader.fieldnames != header.split(','):
            raise ValueError(f'Expected {header}')
        for row in reader:
            if None in row:
                raise ValueError(f'Extra field at row {reader.line_num}.')
            if any(s and ('\n' in s or '\r' in s) for s in row.values()):
                raise ValueError(f'Check quoting at row {reader.line_num}. Use one CSV record per line.')
            yield reader.line_num, row
    except csv.Error as exc:
        raise ValueError(f'Malformed CSV near row {reader.line_num + 1}. {exc}') from None


def check_labels(expected, actual, kind):
    if expected is None:
        return
    wanted = set(expected)
    if not wanted or '' in wanted or len(wanted) != len(expected):
        raise ValueError(f'Use distinct, nonempty expected {kind} labels.')
    observed = set(actual)
    missing, extra = sorted(wanted - observed), sorted(observed - wanted)
    if missing or extra:
        details = []
        if missing: details.append(f'Missing {kind} labels {missing}')
        if extra: details.append(f'Unexpected {kind} labels {extra}')
        raise ValueError('. '.join(details))


def number(text):
    try:
        raw = text.strip().replace('−', '-')
        n = Decimal(raw)
        f = float(n)
        if '_' in raw or not (isfinite(f) and (f != 0 or n == 0)):
            raise ValueError
        return f, raw.replace('-', '−')
    except (InvalidOperation, ValueError, TypeError, AttributeError):
        raise ValueError(f'Expected a finite number, received {text!r}') from None


def span(text, size):
    """Conservative spacing estimate. Inspect actual glyphs in the chosen renderer."""
    def em(c):
        if unicodedata.east_asian_width(c) in 'WF': return 1.05
        if c in 'MW@%wm': return 1.0
        if c in 'il.,:;|! ': return .36
        return .76 if c.isupper() else .58
    return sum(em(c) for c in text)*size


def wrap(s, available, size):
    lines = []
    for word in s.split():
        if span(word,size)>available:
            raise LayoutError('A word is too wide. Shorten the label or use a wider layout.')
        if lines and span(lines[-1]+' '+word,size)<=available:
            lines[-1]+=' '+word
        else:
            lines.append(word)
    return lines


def build(args):
    ticks = [number(t) for t in args.ticks]
    null, _ = number(args.null)
    if len(ticks)<2 or any(a[0]>=b[0] for a,b in zip(ticks,ticks[1:])):
        raise ValueError('Supply at least two distinct ticks in ascending order.')
    axis=' '.join(args.axis.split())
    interval=' '.join(args.interval.split())
    if not axis or not interval:
        raise ValueError('Give the axis and interval descriptions.')
    kind=args.measure
    if kind=='auto':
        if re.search(r'\b(?:log(?:arithm)?(?: of)?[ (–-]+(?:risk|odds|rate|hazard|ratio|rr|hr|or)\b|ln\s*\()',axis,re.I):
            raise ValueError('Specify --measure difference for log-transformed contrasts or ratio for original ratios.')
        if (re.search(r'\bratios?\b',axis,re.I) or re.search(r'\b[aA]?(?:RR|HR|OR)\b',axis)) and not re.search(r'\b(?:difference|change|logit)\b',axis,re.I):
            kind='ratio'
        elif re.search(r'\bdifference\b',axis,re.I):
            kind='difference'
    if kind=='ratio' and null!=1:
        raise ValueError('An untransformed effect ratio needs --null 1. Check the measure and scale.')
    if kind=='difference' and null!=0:
        raise ValueError('A difference needs --null 0. Check the measure and scale.')
    left,right=ticks[0][0],ticks[-1][0]
    if not left<=null<=right: raise ValueError('The reference must lie on the axis.')
    if args.log and left<=0: raise ValueError('A log axis requires positive values.')
    transform=log if args.log else float
    extent=transform(right)-transform(left)
    if not isfinite(extent) or extent<=0: raise ValueError('Rescale the axis limits.')
    rows,seen=[],set()
    with args.csv.open(newline='',encoding='utf-8-sig') as src:
        for line_num,row in csv_rows(src,'label,estimate,lower,upper'):
            label=' '.join((row['label'] or '').split())
            if not label or label in seen:
                raise ValueError(f'Missing or duplicate label at row {line_num}.')
            seen.add(label)
            values=[]
            for field in ('estimate','lower','upper'):
                if not (row[field] or '').strip():
                    raise ValueError(f'Row {line_num} ({label}) is missing {field}.')
                try:
                    values.append(number(row[field]))
                except ValueError as exc:
                    raise ValueError(f'Row {line_num} ({label}) has invalid {field}. {exc}') from None
            (point,p),(low,lo),(high,hi)=values
            if not left<=low<=point<=high<=right or (kind=='ratio' and low<0):
                raise ValueError(f'Check interval order, domain and axis limits for {label}. No clipping applied.')
            value=f'{p} ({interval} {lo} to {hi})'
            rows.append((label,value,point,low,high))
    check_labels(getattr(args,'expected_label',None),seen,'series')
    if not rows: raise ValueError('No estimates supplied.')
    preferred = 85 if len(rows)==1 else 100 if len(rows)==2 else 121 if len(rows)<=4 else 156
    def draw(mm):
        return render(args, mm, rows, ticks, null, axis, transform, extent)
    return fit_layout(draw, args.width_mm, preferred)


def render(args, mm, rows, ticks, null, axis, transform, extent):
    if not 45<=mm<=600: raise ValueError('Use a width from 45 to 600 mm or a custom layout.')
    size=args.font_pt if args.font_pt is not None else 10
    if not 5<=size<=24: raise ValueError('Specify a legible type size from 5 to 24 pt.')
    width=round(mm*72/25.4,5)
    ticksize=size if args.font_pt is not None else size-.5
    margin=max(20 if mm>=115 else 12,span(ticks[0][1],ticksize)/2+3,span(ticks[-1][1],ticksize)/2+3)
    if margin*2+60>width: raise LayoutError('Shorten tick labels or increase width.')
    left,right=ticks[0][0],ticks[-1][0]
    def x(val):
        return margin+(width-2*margin)*((transform(val)-transform(left))/extent)
    for a,b in zip(ticks,ticks[1:]):
        if x(b[0])-x(a[0])<(span(a[1],ticksize)+span(b[1],ticksize))/2+4:
            raise LayoutError('Reduce tick density or shorten tick labels.')
    title=axis+(' (log scale)' if args.log else '')
    desc='. '.join(f'{r[0]}, {r[1]}' for r in rows)
    if any(ord(c)<32 for c in title+desc): raise ValueError('Remove control characters from text.')
    out=[]
    def line(a,b,c,d,color='#323a40',weight=.8,dash=''):
        out.append(f'<line x1="{a:.4f}" y1="{b:.3f}" x2="{c:.4f}" y2="{d:.3f}" stroke="{color}" stroke-width="{weight}"{dash}/>')
    def text(a,b,s,anchor='middle',weight='normal',pt=size):
        out.append(f'<text x="{a:.4f}" y="{b:.3f}" text-anchor="{anchor}" font-weight="{weight}" font-size="{pt:g}">{svg_label(s,pt)}</text>')
    single=len(rows)==1
    y=size*.35 if single else 0
    pitch=size*1.32
    ink='#086762'
    narrow=[]
    for i,(label,value,point,low,high) in enumerate(rows,1):
        out.append(f'<g id="estimate-{i}">')
        fit=width-2*margin if single else width-16
        y+=pitch
        if not single and span(label,size)+span(value,size)+size<=fit:
            text(8,y,label,'start','bold')
            text(width-8,y,value,'end')
        else:
            names=wrap(label,fit,size)
            for j,part in enumerate(names+wrap(value,fit,size)):
                if j: y+=pitch
                text(margin if single else 8,y,part,'start','bold' if j<len(names) else 'normal')
        radius=min(4.4,size*.39)
        tiny=min(x(point)-x(low),x(high)-x(point))<=radius+1
        y+=max(18,size*(2.4 if single else 1.9))
        dot_y=y
        if tiny:
            narrow.append(label)
            y+=radius+8
        line(x(null),dot_y-9,x(null),y+9,'#59626b',.9,' stroke-dasharray="3 2"')
        line(x(low),y,x(high),y,ink,1.5)
        for end in (low,high): line(x(end),y-4,x(end),y+4,ink,1.15)
        out.append(f'<circle cx="{x(point):.4f}" cy="{dot_y:.3f}" r="{radius:.3f}" fill="{ink}" stroke="white" stroke-width="0.6"/>')
        if tiny:
            out.append('<title>Point above interval. See the printed limits for precision.</title>')
        out.append('</g>')
        y+=14
    out.append('<g id="axis">')
    baseline=y+5
    line(x(left),baseline,x(right),baseline)
    for tick,label in ticks:
        line(x(tick),baseline,x(tick),baseline+3)
        text(x(tick),baseline+5+ticksize,label,pt=ticksize)
    y=baseline+ticksize+10
    axis_lines=wrap(axis,width-12,size)
    if args.log:
        suffix='(log scale)'
        if span(axis_lines[-1]+' '+suffix,size)<=width-12:
            axis_lines[-1]+=' '+suffix
        elif span(suffix,size)<=width-12:
            axis_lines.append(suffix)
        else:
            raise LayoutError('Widen the axis to fit the log scale label.')
    for part in axis_lines:
        y+=pitch
        text(width/2,y,part)
    height=y+size*.65
    if height*mm/width > 230:
        print('Tall figure. Check the available height with the caption. Consider splitting the series across aligned panels.',file=sys.stderr)
    if narrow:
        desc+='. Point above the limits for '+', '.join(narrow)+'. Read the printed endpoints.'
        print('Check narrow limits for '+', '.join(narrow)+'. Point placed above interval. Give exact limits and explain the offset in the caption.',file=sys.stderr)
    pre=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height:.4f}" width="{mm:g}mm" height="{height*mm/width:.5f}mm" data-plot="interval" data-min-pt="{ticksize:g}" role="img" aria-labelledby="title description">',
         f'<title id="title">{escape(title)}</title><desc id="description">{escape(desc)}</desc>',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<g font-family="{args.font}" fill="#111111">']
    return '\n'.join(pre+out+['</g></g></svg>',''])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv',type=Path)
    parser.add_argument('svg',type=Path)
    parser.add_argument('--axis',required=True)
    parser.add_argument('--interval',required=True)
    parser.add_argument('--expected-label',action='append',type=lambda s:' '.join(s.split()),
                        help='Repeat for each series in the independent analysis plan.')
    parser.add_argument('--ticks',required=True,nargs='+')
    parser.add_argument('--null',required=True)
    parser.add_argument('--log',action='store_true')
    parser.add_argument('--measure',choices=('auto','ratio','difference','other'),default='auto')
    parser.add_argument('--width-mm',type=float,help='Fixed print width in mm. Default adapts to the data and labels.')
    parser.add_argument('--font-pt',type=float)
    parser.add_argument('--font',choices=('Arial, Helvetica, sans-serif','Times New Roman, serif'),default='Times New Roman, serif')
    args=parser.parse_args()
    try:
        if args.svg.suffix.lower()!='.svg' or args.csv.resolve()==args.svg.resolve():
            raise ValueError('Use a separate SVG output file.')
        args.svg.write_text(build(args),encoding='utf-8')
    except (ValueError,OSError,csv.Error) as exc:
        parser.error(str(exc))


if __name__=='__main__': main()
