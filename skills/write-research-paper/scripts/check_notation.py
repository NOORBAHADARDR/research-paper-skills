#!/usr/bin/env python3
"""Read-only screen for scientific notation in DOCX, SVG and text. Python 3.10+."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
DIGITS = '0123456789+−=()'
BASE = {'sub': DIGITS+'aehijklmnoprstuvxβγρφχ', 'super': DIGITS+'in'}
CHARS = {'sub': '₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓᵦᵧᵨᵩᵪ', 'super': '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁱⁿ'}
MAP = {k: str.maketrans(BASE[k], v) for k, v in CHARS.items()}
FLAT = str.maketrans(''.join(CHARS.values()), ''.join(BASE.values()))


def parts(s):
    """Convert explicit Unicode digits, signs and supported indices to text plus roles."""
    for token in re.findall(f'[{CHARS["sub"]}]+|[{CHARS["super"]}]+|[^{CHARS["sub"]}{CHARS["super"]}]+', s):
        role = next((k for k,v in CHARS.items() if token[0] in v), '')
        yield token.translate(FLAT), role


def show(s, role):
    return s.replace('-', '−').translate(MAP[role]) if role in MAP else s


def norm(s):
    return ' '.join(s.replace('µ','μ').split())


def flat(s):
    return norm(s.translate(FLAT)).replace('−','-')


def word_text(node, counts, role=''):
    if node.tag in (W+'del', W+'moveFrom', W+'instrText', W+'drawing', W+'pict'):
        return ' '
    if node.tag in (W+'tab', W+'br', W+'cr'):
        return ' '
    if node.tag == W+'r':
        va = node.find(W+'rPr/'+W+'vertAlign')
        if va is not None:
            align = va.get(W+'val')
            if align in ('subscript','superscript'):
                role = align[:-6]
                counts['native_'+align+'_runs'] += 1
    if node.tag in (M+'sup', M+'sub'):
        role = 'super' if node.tag == M+'sup' else 'sub'
    if node.tag in (W+'t', M+'t'):
        return show(node.text or '', role)
    if node.tag == M+'oMath':
        counts['equations'] += 1
    join = ' ' if node.tag in (M+'f',M+'nary',M+'m',M+'mr',M+'rad') else ''
    return join.join(word_text(child, counts, role) for child in node)


def svg_text(node, counts, role=''):
    if node.tag.split('}')[-1] not in ('text','tspan','textPath','a'):
        return ''
    style = node.get('style','')
    val = re.search(r'baseline-shift\s*:\s*([^;\s]+)',style)
    shift = val[1] if val else node.get('baseline-shift')
    if shift in ('super','sub'):
        role = shift
    elif shift in ('baseline','0'):
        role = ''
    elif node.get('data-script') in ('sub','super','base'):
        # Our generated numeric dy spans alternate from the previous baseline.
        role = node.get('data-script')
        if not node.get('dy') or not node.get('font-size'):
            counts['incomplete_script_spans'] += 1
    elif shift or node.get('dy'):
        counts['manual_position_checks'] += 1
    if node.tag.split('}')[-1]=='text' and any('data-script' in t.attrib for t in node):
        size = float(node.get('font-size','0'))
        offset = 0
        for child in node:
            mode = child.get('data-script')
            if mode not in ('sub','super','base'):
                continue
            offset += float(child.get('dy','0'))
            expected = {'base':0,'sub':.22,'super':-.38}[mode]*size
            if not (size > 0 and abs(offset - expected) < .001):
                counts['incomplete_script_spans'] += 1
    return show(node.text or '', role) + ''.join(
        svg_text(child, counts, role) + show(child.tail or '', role) for child in node)


def extract(path, counts, flags):
    ext = path.suffix.lower()
    if ext == '.docx':
        with ZipFile(path) as doc:
            for member in ('word/document.xml','word/footnotes.xml','word/endnotes.xml'):
                if member != 'word/document.xml' and member not in doc.namelist():
                    continue
                root = ET.fromstring(doc.read(member))
                for i,p in enumerate(root.iter(W+'p'),1):
                    where=f'{Path(member).stem} paragraph {i}'
                    for t in p.iter(W+'t'):
                        value=t.text or ''
                        if value != value.translate(FLAT):
                            flags.append([where,'Check literal script glyphs and use native Word formatting where appropriate',
                                          ''.join(c for c in value if c!=c.translate(FLAT))])
                    yield where, word_text(p,counts)
                if member == 'word/document.xml':
                    fields = [f.get(W+'instr','') for f in root.iter(W+'fldSimple')]
                    for p in root.iter(W+'p'):
                        fields.extend(''.join(t.text or '' for t in p.iter(W+'instrText')).split('\n'))
                    marks = {b.get(W+'name') for b in root.iter(W+'bookmarkStart')}
                    for f in fields:
                        counts['equation_sequences'] += len(re.findall(r'\bSEQ\s+"?Equation\b',f,re.I))
                        for ref in re.findall(r'\bREF\s+"?(Eq_[A-Za-z0-9_]+)',f,re.I):
                            if ref not in marks:
                                flags.append(['document','Check missing equation bookmark',ref])
        return
    if ext == '.svg':
        root = ET.parse(path).getroot()
        for i,t in enumerate(root.findall('.//{*}text'),1):
            yield f'SVG text {i}',svg_text(t,counts)
        if counts['incomplete_script_spans'] or counts['manual_position_checks']:
            flags.append(['SVG','Inspect custom baseline positions or incomplete script spans',''])
        return
    if ext not in ('.txt','.md'):
        raise ValueError('Use .docx, .svg, .txt or .md. Inspect raster and PDF renderings separately.')
    for i,line in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1):
        yield f'line {i}',line


RULES = [
    ('Possible flattened chemical formula or charge',
     r'(?<![\w./])(?:H2O|CO2|H2SO4|CaCO3|NH4[+⁺]?|SO4(?:2[-−]|²⁻)?|SO₄2[-−]|NH₄\+|Ca2\+|Mg2\+|Fe[23]\+|NO3[-−]?|H2O2|O2|H3O\+)(?!\w)'),
    ('Check isotope mass number', r'(?<![\w./])(?:δ\s*)?(?:13C|15N|18O|14C)\b'),
    ('Possible flattened power or index', r'(?<!\w)(?:R2|χ2|[cmk]?m[23]|(?:[ckmµμun]?g|[mµμun]?mol|[mµμu]?L|[cmk]?m|s|h)[−-][123])\b'),
    ('Check scientific notation',r'(?<![\w.])(?:\d+(?:\.\d+)?\s*(?:[xX*]\s*10|×\s*10(?:\^|[-−+]\d+))|\d+(?:\.\d+)?[Ee][+-]?\d+)\b'),
    ('Check literal markup or missing character',r'\\(?:frac|sqrt|sum|int|times|pm|alpha|beta|mu|delta|chi|mathrm|text)\b|[A-Za-z0-9χ]\^(?:\{[^}]+\}|[−+-]?\d+)|_\{[^}]+\}|�|□'),
    ('Check value and unit spacing',r'(?<!\w)\d+(?:\.\d+)?(?:°C|[mµμn]m|mg|mL|kg)\b')
]


def screen(path, expected, equations):
    counts, flags = Counter(), []
    records = [(where, norm(s)) for where,s in extract(path,counts,flags) if s.strip()]
    if not records:
        flags.append(['file','No inspectable text. Check outlines, images and unsupported objects',''])
    for where,s in records:
        for issue,rule in RULES:
            for m in re.finditer(rule,s):
                flags.append([where,issue,m[0]])
    for token in expected:
        target = norm(token)
        if not target:
            raise ValueError('An expected label must contain text')
        if not any(target in s for _,s in records):
            flags.append(['file','Expected expression absent or changed', token])
        if target != target.translate(FLAT):
            for where,s in records:
                for hit in re.finditer(re.escape(flat(target)),flat(s)):
                    part = s[hit.start():hit.end()]
                    if part != target:
                        if not ((hit.start() and s[hit.start()-1]=='_') or s[hit.end():hit.end()+1]=='_'):
                            flags.append([where,'Check position or sign against '+token,part])
    if equations is not None:
        if path.suffix.lower() != '.docx' or equations < 0:
            raise ValueError('Use a nonnegative equation count with DOCX only')
        if counts['equations'] != equations:
            flags.append(['document','Unexpected native equation count',counts['equations']])
    counts['text_blocks'] = len(records)
    return {'scope':'Review candidates only. Reads Word body and notes, simple SVG text or UTF-8 lines. '
            'No glyph, italic, scientific, field refresh or visual validation. Check the final render.',
            'counts':dict(counts),'review':[dict(location=k,issue=i,token=t) for k,i,t in flags]}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--expect',action='append',default=[],help='Repeat for each required expression')
    p.add_argument('--equations',type=int,help='Expected number of native Word math objects')
    a=p.parse_args()
    try:
        result=screen(a.path,a.expect,a.equations)
        print(json.dumps(result,ensure_ascii=False,indent=2))
        sys.exit(1 if result['review'] else 0)
    except (ValueError, OSError, KeyError, BadZipFile, ET.ParseError, RuntimeError) as exc:
        p.error(str(exc))
