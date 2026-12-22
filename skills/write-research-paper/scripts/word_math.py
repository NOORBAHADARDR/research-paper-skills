"""Editable Word notation helpers for new content. Requires python-docx."""
from copy import deepcopy
import re
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Emu
from docx.enum.text import WD_TAB_ALIGNMENT, WD_ALIGN_PARAGRAPH
from check_notation import parts


def inline(paragraph, value, italic=False, font=None):
    """Explicit Unicode signs, digits and supported indices become native Word script runs."""
    for s, role in parts(value):
        run = paragraph.add_run(s)
        if font:
            run.font.name = font
        run.italic = italic and not role
        if role == 'sub':
            run.font.subscript = True
        if role == 'super':
            run.font.superscript = True


def element(tag, **attrs):
    e = OxmlElement(tag)
    for key, value in attrs.items():
        e.set(qn(tag.split(':')[0]+':'+key), str(value))
    return e


def group(tag, *items):
    result = element('m:'+tag)
    for item in items:
        if isinstance(item, (tuple, list)):
            result.extend(group('e',*item))
        elif isinstance(item, str):
            result.append(symbol(item))
        else:
            result.append(deepcopy(item))
    return result


def symbol(value, italic=False):
    """Set italic=True for a variable. Numbers, functions and units are upright."""
    run = element('m:r')
    prop = element('m:rPr')
    prop.append(element('m:sty', val='i' if italic else 'p'))
    run.append(prop)
    text = element('m:t')
    text.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
    text.text = value
    run.append(text)
    return run


def fraction(numerator, denominator):
    return group('f',group('num',numerator),group('den',denominator))


def overbar(value):
    return group('bar',group('barPr',element('m:pos',val='top')),group('e',value))


def root(value, degree=None):
    props=group('radPr',element('m:degHide',val='1' if degree is None else '0'))
    return group('rad',props,group('deg') if degree is None else group('deg',degree),group('e',value))


def indexed(base, sub=None, sup=None):
    if sub is None and sup is None:
        raise ValueError('Supply an index or power')
    tag = 'sSubSup' if sub is not None and sup is not None else ('sSub' if sub is not None else 'sSup')
    result = group(tag,group('e',base))
    if sub is not None:
        result.append(group('sub',sub))
    if sup is not None:
        result.append(group('sup',sup))
    return result


def nary(op, lower, upper, body):
    if op not in ('∑','∫','∏'):
        raise ValueError('Choose a sum, integral or product')
    prop=group('naryPr',element('m:chr',val=op),
               element('m:limLoc',val='subSup' if op=='∫' else 'undOvr'))
    return group('nary',prop,group('sub',lower),group('sup',upper),group('e',body))


def matrix(rows):
    if not rows or not rows[0] or any(len(row)!=len(rows[0]) for row in rows):
        raise ValueError('Specify a nonempty rectangular matrix')
    prop=group('dPr',element('m:begChr',val='['),element('m:endChr',val=']'))
    body=group('m',*[group('mr',*[group('e',cell) for cell in row]) for row in rows])
    return group('d',prop,group('e',body))


def field(paragraph, code, cache):
    run = paragraph.add_run()
    run._r.append(element('w:fldChar',fldCharType='begin'))
    instr=element('w:instrText')
    instr.set('{http://www.w3.org/XML/1998/namespace}space','preserve')
    instr.text=' '+code+' '
    run._r.append(instr)
    run._r.append(element('w:fldChar',fldCharType='separate'))
    paragraph.add_run(str(cache))
    paragraph.add_run()._r.append(element('w:fldChar',fldCharType='end'))


def display(doc, items, key=None):
    """Append a native display to a new, single-column manuscript. None omits numbering."""
    body=doc._element.body
    if key is not None:
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,36}',key):
            raise ValueError('Use a short unique ASCII bookmark key beginning with a letter')
        name='Eq_'+key
        marks=body.findall('.//'+qn('w:bookmarkStart'))
        if any(m.get(qn('w:name'),'').lower()==name.lower() for m in marks):
            raise ValueError('Duplicate equation bookmark')
        next_id=1+max([int(m.get(qn('w:id'))) for m in marks]+[0])
        codes=[t.text or '' for t in body.iter(qn('w:instrText'))]
        codes.extend(t.get(qn('w:instr'),'') for t in body.iter(qn('w:fldSimple')))
        number=1+sum(bool(re.match(r'\s*SEQ\s+"?Equation\b',t,re.I)) for t in codes)
    sec=doc.sections[-1]
    width=sec.page_width-sec.left_margin-sec.right_margin
    p=doc.add_paragraph()
    p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    fmt=p.paragraph_format
    fmt.keep_together=True
    fmt.tab_stops.add_tab_stop(Emu(width//2),WD_TAB_ALIGNMENT.CENTER)
    fmt.tab_stops.add_tab_stop(Emu(width),WD_TAB_ALIGNMENT.RIGHT)
    p.add_run('\t')
    p._p.append(group('oMath',items))
    if key is None:
        return None
    p.add_run('\t(')
    p._p.append(element('w:bookmarkStart',id=next_id,name=name))
    field(p,r'SEQ Equation \* ARABIC',number)
    p._p.append(element('w:bookmarkEnd',id=next_id))
    p.add_run(')')
    return name, number


def reference(paragraph, target):
    """Append the linked number in parentheses, using the handle returned by display."""
    name,n=target
    if not re.fullmatch(r'Eq_[A-Za-z][A-Za-z0-9_]{0,36}',name) or type(n)!=int or n<1:
        raise ValueError('Use the reference returned by display')
    paragraph.add_run('(')
    field(paragraph,'REF '+name+r' \h',n)
    paragraph.add_run(')')
