#!/usr/bin/env python3
"""Screen English DOCX references, citations and cross-references locally, read-only."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
RID = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
NAME = r'(?P<kind>fig(?:ure)?s?\.?|tables?)'
NUMBER = r'S?\d{1,4}'
CAPTION = re.compile(r'^' + NAME + r'\s+(' + NUMBER + r')(?=\s|[.:)]|$)', re.I)
ITEM = NUMBER + r'[a-z]?'
JOIN = r'(?:,\s*(?:and\s+)?|\s+and\s+|\s*[–—-]\s*)'
MENTION = re.compile(r'\b' + NAME + r'\s+(?P<ids>' + ITEM + r'(?:' + JOIN + ITEM + r')*)(?![\w.]*\d)\b', re.I)
DOI = re.compile(r'(?<![\w.])10\.\d{4,9}/[^\s<>"\u201d]+', re.I)
SURNAME = r"[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:[’'-][^\W\d_]+)*"
YEAR = r'(?:18|19|20)\d{2}[a-z]?'
AUTHORS = rf'({SURNAME})(?: et al\.| (?:and|&) {SURNAME})?'
YEARS = rf'{YEAR}(?:,\s*{YEAR})*'
NARRATIVE = re.compile(rf'\b{AUTHORS}\s+\(({YEARS})(?:,\s*[^()]*)?\)')
PAREN = re.compile(rf'(?:^|;)\s*(?:see\s+|e\.g\.,\s*)?{AUTHORS},\s*({YEARS})(?=,|;|$)')
BRACKETS = re.compile(r'\[\s*\d{1,5}\s*\]\s*[-–—]\s*\[\s*\d{1,5}\s*\]'
                      r'|\[\s*\d{1,5}(?:\s*[,;–—-]\s*\d{1,5})*\s*\]')
LABEL = re.compile(r'^(?:\[(\d{1,5})\]|\((\d{1,5})\)|(\d{1,5})[.)](?!\d))\s*')
ENTRY = re.compile(rf'^({SURNAME}),\s+[A-ZÀ-ÖØ-Þ]\..{{0,500}}?\(({YEAR})(?:,|\))')


def panel_list(text):
    """Use explicit legends only. A drawing cannot be inspected from its caption."""
    found=re.search(r'\b[Pp]anels?\s+([A-Za-z](?:(?:,\s*(?:and\s+)?|\s+and\s+|\s*[-–]\s*)[A-Za-z])+)\b',text)
    if not found:
        return set()
    labels=set()
    for part in re.split(r',\s*(?:and\s+)?|\s+and\s+',found[1].upper(),flags=re.I):
        bounds=re.split(r'\s*[-–]\s*',part)
        if len(bounds)>2 or any(len(x)!=1 for x in bounds) or bounds[-1]<bounds[0]:
            return set()
        labels.update(chr(n) for n in range(ord(bounds[0]),ord(bounds[-1])+1))
    return labels


def kind(label):
    return 'Figure' if label.lower().startswith('f') else 'Table'


def numbers(text):
    for group in re.split(r',\s*(?:and\s+)?|\s+and\s+', text, flags=re.I):
        values = re.findall(NUMBER, group.upper())
        if len(values) == 2:
            a, b = values
            prefix = 'S' if a.startswith('S') else ''
            lo, hi = int(a.lstrip('S')), int(b.lstrip('S'))
            if a.startswith('S') == b.startswith('S') and 0 < hi-lo <= 100:
                yield from (prefix + str(i) for i in range(lo, hi+1))
                continue
        yield from values


def normalise(doi):
    doi = unquote(doi).lower().rstrip('.,;:')
    while doi.endswith(')') and doi.count(')') > doi.count('('):
        doi = doi[:-1]
    return doi


def projected(root, limits):
    """Approximate the proposed reading without accepting edits in the file."""
    pending=[root]
    while pending:
        node=pending.pop()
        for child in list(node):
            if child.tag in (W+'del', W+'moveFrom') or (
                child.tag == W+'tr' and child.find('./'+W+'trPr/'+W+'del') is not None
            ):
                node.remove(child)
                limits.add('Tracked revisions present. Compare the proposed reading with Word.')
                continue
            elif child.tag in (W+'ins', W+'moveTo', W+'moveFromRangeStart'):
                limits.add('Tracked revisions present. Compare the proposed reading with Word.')
            elif child.tag in (W+'drawing', W+'pict', W+'object', W+'txbxContent', W+'altChunk'):
                node.remove(child)
                limits.add('Inspect drawings, text boxes and embedded or linked content separately.')
                continue
            pending.append(child)


def visible_text(elem):
    separators = {W+'tab': ' ', W+'br': ' ', W+'cr': ' '}
    return ''.join((n.text or '') if n.tag == W+'t' else separators.get(n.tag, '')
                   for n in elem.iter()).strip()


def paragraphs(doc, limits, coverage):
    """Yield one stream per story, with note-local hyperlink relationships."""
    for part in ('document', 'footnotes', 'endnotes'):
        if part == 'document':
            root = ET.fromstring(doc.read('word/document.xml')).find(W+'body')
            if root is None:
                raise ValueError('Missing document body')
            sections = [('body',root)]
        else:
            note = part[:-1]
            ids = {n.get(W+'id') for n in body.iter(W+note+'Reference')}
            if not ids:
                continue
            try:
                root = ET.fromstring(doc.read('word/'+part+'.xml'))
            except (KeyError, ET.ParseError):
                limits.add('Missing or unreadable linked '+part+'. Check note citations separately.')
                continue
            sections = [(note+':'+n.get(W+'id'),n) for n in root.findall(W+note)
                        if n.get(W+'id') and n.get(W+'id') in ids and n.get(W+'type','normal')=='normal']
            if len(sections)!=len(ids) or {n.get(W+'id') for _,n in sections}!=ids:
                limits.add('Unresolved or duplicate '+note+' identifiers. Inspect notes manually.')
        relpath = 'word/_rels/'+part+'.xml.rels'
        rels = {}
        if relpath in doc.namelist():
            rels = {e.get('Id'):e.get('Target','') for e in ET.fromstring(doc.read(relpath))
                    if e.get('Type','').endswith('/hyperlink')}
        for prefix, section in sections:
            projected(section,limits)
            if prefix=='body':
                body=section
            rows=list(section.iter(W+'p'))
            coverage[prefix]=len(rows)
            yield prefix, rows, rels


def inspect_fields(rows, prefix, fields, notes, limits):
    """Track common reference fields across paragraphs. Never export their instructions."""
    stack=[]
    def record(field):
        code=''.join(field['parts']).strip().upper()
        kind=next((k for part,k in [('EN.CITE.DATA','EndNote data'),('EN.CITE','EndNote citation'),
                   ('EN.REFLIST','EndNote bibliography'),('ZOTERO','Zotero'),('CSL_','CSL'),
                   ('MENDELEY','Mendeley'),('CITATION','Word citation'),('BIBLIOGRAPHY','Word bibliography')]
                   if part in code[:60]),None)
        if kind:
            limits.add('Citation fields contain cached results. Verify live fields and refresh in the reference manager on an authorised copy.')
            fields.append(dict(location=field['location'],kind=kind,cached=field['cached'],dirty=field['dirty']))
            if kind!='EndNote data' and (field['dirty'] or not field['cached']):
                notes.append(dict(issue='Check stale or missing citation field result',location=field['location']))

    for i,p in enumerate(rows,1):
        location=f'{prefix}:p{i}'
        for e in p.iter():
            event=e.get(W+'fldCharType')
            if e.tag==W+'fldSimple' or event=='begin':
                dirty=e.get(W+'dirty','').lower() in ('1','true','on')
                state=dict(location=location,parts=[],dirty=dirty,cached=False,result=False)
                if e.tag==W+'fldSimple':
                    state.update(parts=[e.get(W+'instr','')],cached=bool(visible_text(e)))
                    record(state)
                else:
                    stack.append(state)
            elif e.tag==W+'instrText':
                if stack:
                    stack[-1]['parts'].append(e.text or '')
                else:
                    notes.append(dict(issue='Orphaned Word field instruction',location=location))
            elif event in ('separate','end'):
                if not stack:
                    notes.append(dict(issue='Unmatched Word field marker',location=location))
                elif event=='end':
                    record(stack.pop())
                else:
                    stack[-1]['result']=True
            elif e.tag==W+'t' and (e.text or '').strip():
                for field in stack:
                    if field['result']:
                        field['cached']=True
    for field in stack:
        record(field)
        notes.append(dict(issue='Unclosed Word field',location=field['location']))


def groups(text):
    # Temporary EndNote record numbers refer to a library, not bibliography positions.
    for marker in re.finditer(r'\{[^{}]*#\d+[^{}]*\}',text):
        ids = re.findall(r'#(\d+)\b', marker[0])
        if ids and (',' in marker[0] or marker[0].lstrip('{ ').startswith('#')):
            yield marker, 'endnote-temporary', ids
    for match in NARRATIVE.finditer(text):
        yield match, 'author-year', [(match[1].casefold(),y) for y in re.findall(YEAR,match[2])]
    for group in re.finditer(r'\(([^()]*)\)',text):
        keys=[(m[1].casefold(), y) for m in PAREN.finditer(group[1]) for y in re.findall(YEAR,m[2])]
        if keys:
            yield group, 'author-year', keys
    for group in BRACKETS.finditer(text):
        # Avoid interpreting an interval or a bracketed year as a citation.
        if re.search(r'\b(?:CI|CrI|IQR|range|confidence interval)\s*[:,=]?\s*$',
                     text[max(0,group.start()-40):group.start()],re.I):
            continue
        nums=list(map(int,re.findall(r'\d+',group[0])))
        if 0 in nums or all(1800<=n<=2099 for n in nums):
            continue
        keys=[]
        for item in re.split(r'[,;]',group[0][1:-1]):
            bounds=list(map(int,re.findall(r'\d+',item)))
            lo,hi=bounds[0],bounds[-1]
            if hi<lo or hi-lo>500 or len(bounds)>2:
                keys=None
                break
            keys.extend(range(lo,hi+1))
        yield group, 'numeric', keys


def check(path):
    limits=set()
    notes, fields, occurrences, references = [], [], [], []
    coverage={}
    with ZipFile(path) as doc:
        sections=list(paragraphs(doc,limits,coverage))
    captions, mentions, dois = (defaultdict(list) for _ in range(3))
    temporary = defaultdict(list)
    citations, sources = defaultdict(list), defaultdict(list)
    numeric, numbered = defaultdict(list), defaultdict(list)
    panel_refs, panels, outside = [], {}, []
    for prefix,rows,rels in sections:
        inspect_fields(rows,prefix,fields,notes,limits)
        in_list=False
        for index,p in enumerate(rows,1):
            location=f'{prefix}:p{index}'
            i=index if prefix=='body' else location
            text=visible_text(p)
            if not text:
                continue
            style = p.find('./'+W+'pPr/'+W+'pStyle')
            style = style.get(W+'val','').lower() if style is not None else ''
            if text.casefold().rstrip(':') in ('references','bibliography','works cited'):
                in_list=True
                continue
            if style.startswith('heading') or (in_list and re.fullmatch(
                    r'appendi(?:x|ces)(?:\s+[a-z]|\s+\d+)?[.:]?',text,re.I)):
                in_list=False
            if style.startswith(('toc','tableoffigures')):
                continue
            if in_list or style in ('bibliography','references','reference'):
                label=LABEL.match(text)
                number=None
                if label:
                    number=int(next(v for v in label.groups() if v))
                    numbered[number].append(i)
                elif p.find('./'+W+'pPr/'+W+'numPr') is not None:
                    limits.add('Inspect automatic bibliography numbering in Word.')
                author=ENTRY.match(text[label.end():] if label else text)
                key=(author[1].casefold(),author[2]) if author else None
                if key:
                    sources[key].append(i)
                shown={normalise(d) for d in DOI.findall(text)}
                linked=set()
                mismatched=False
                for link in p.iter(W+'hyperlink'):
                    target=rels.get(link.get(RID),'').split('?',1)[0].split('#',1)[0]
                    actual={normalise(d) for d in DOI.findall(unquote(target))}
                    printed={normalise(d) for d in DOI.findall(visible_text(link))}
                    linked.update(actual)
                    if printed and not actual:
                        notes.append(dict(issue='Visible DOI has a target without a recognisable DOI',paragraphs=[i]))
                    elif printed and actual!=printed:
                        mismatched=True
                if mismatched or (shown and linked and shown!=linked):
                    notes.append(dict(issue='DOI text and hyperlink differ',paragraphs=[i]))
                for value in sorted(shown|linked):
                    dois[value].append(i)
                references.append(dict(location=location,text=text,number=number,
                                       key=' '.join(key) if key else None,
                                       visible_dois=sorted(shown),linked_dois=sorted(linked)))
                continue
            for match,kind_id,keys in sorted(groups(text),key=lambda x:x[0].start()):
                group=f'{location}@{match.start()}'
                if keys is None:
                    notes.append(dict(issue='Inspect ambiguous or long numeric range',marker=match[0],location=location))
                    continue
                if kind_id == 'endnote-temporary':
                    limits.add('Temporary EndNote citations require the matching library. Check each record and the formatted bibliography separately.')
                    notes.append(dict(issue='Unformatted EndNote citation group',location=location))
                destination = {'numeric':numeric,'author-year':citations,'endnote-temporary':temporary}[kind_id]
                for pos,key in enumerate(keys,1):
                    destination[key].append(i)
                    occurrences.append(dict(id=f'{group}/{pos}',group=group,marker=match[0],
                                            kind=kind_id,key=' '.join(key) if kind_id=='author-year' else str(key),
                                            location=location,offset=match.start()))
            external=[]
            for link in p.iter(W+'hyperlink'):
                url=rels.get(link.get(RID),'')
                shown=''.join(e.text or '' for e in link.iter(W+'t'))
                at=text.find(shown)
                if at>=0 and url.startswith(('https://','http://')) and text.count(shown)==1:
                    external.append((at,at+len(shown)))
            cap = CAPTION.match(text)
            start = 0
            if cap and ('caption' in style or text[cap.end():].startswith(('.',':')) or cap.end()==len(text)):
                label = kind(cap['kind'])+' '+cap[2].upper()
                captions[label].append(i)
                panels[label]=panel_list(text[cap.end():])
                start = cap.end()
            for m in MENTION.finditer(text,start):
                if any(a<=m.start() and m.end()<=b for a,b in external):
                    outside.append(dict(label=m[0],paragraph=i))
                    continue
                for suffix in re.finditer(r'\b(S?\d{1,4})([a-z])\b',m['ids'],re.I):
                    panel_refs.append((kind(m['kind'])+' '+suffix[1].upper(),suffix[2].upper(),i))
                for n in numbers(m['ids']):
                    mentions[kind(m['kind'])+' '+n].append(i)
    for label,letter,i in panel_refs:
        if panels.get(label) and letter not in panels[label]:
            notes.append(dict(issue='Panel absent from explicit caption list',label=label+letter,paragraphs=[i]))
    if (citations or numeric) and not references:
        notes.append(dict(issue='Citations found without a recognised bibliography. Confirm whether it was supplied.'))
    if references and not (citations or numeric):
        limits.add('No matching citation syntax detected. Check reference use and numbering manually.')
    if dois:
        limits.add('DOIs compared locally as strings only. Verify each target against the intended work.')
    for cited, listed, scheme in ((citations,sources,'author-year'),(numeric,numbered,'numeric')):
        if not cited or not references:
            continue
        if not listed:
            limits.add(f'No explicit {scheme} reference keys detected. Reconcile these citations manually.')
            continue
        for key in sorted(cited.keys() ^ listed.keys()):
            notes.append(dict(issue=('Check citation without a matching reference' if key in cited else
                                     'Check reference without a matching citation'),
                              key=str(key) if scheme=='numeric' else ' '.join(key),
                              paragraphs=cited.get(key) or listed[key]))
        for key, loc in listed.items():
            if len(loc)>1:
                notes.append(dict(issue='Ambiguous reference key',key=str(key) if scheme=='numeric' else ' '.join(key),
                                  paragraphs=loc))
    for label, loc in captions.items():
        if len(loc)>1:
            notes.append(dict(issue='Repeated caption number', label=label, paragraphs=loc))
        if label not in mentions:
            notes.append(dict(issue='No matching callout found', label=label, paragraphs=loc))
    for label, loc in mentions.items():
        if label not in captions:
            notes.append(dict(issue='No matching caption found', label=label, paragraphs=loc))
    for doi,loc in dois.items():
        if len(loc)>1:
            notes.append(dict(issue='DOI in multiple reference entries', doi=doi, paragraphs=loc))
    return dict(scope='Structural candidates only. English body, tables and linked notes. Verify rendered text, '
                      'fields, artwork, supplements, unrecognised styles, DOI identity and claim support separately.',
                coverage=coverage,limitations=sorted(limits),fields=fields,
                occurrences=occurrences,references=references,
                temporary_endnote_records=len(temporary),
                numeric_candidates=dict(cited_keys=len(numeric),reference_keys=len(numbered)),
                linked_callouts_for_review=outside, panel_callouts=panel_refs,
                author_year_candidates=dict(cited_keys=len(citations),reference_keys=len(sources)),
                captions=dict(captions), callouts=dict(mentions), reference_paragraphs=len(references),
                distinct_reference_dois=len(dois), review=notes)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('document',type=Path)
    try:
        print(json.dumps(check(ap.parse_args().document),indent=2,ensure_ascii=False))
    except (OSError, KeyError, BadZipFile, ET.ParseError, ValueError) as err:
        ap.error(str(err))
