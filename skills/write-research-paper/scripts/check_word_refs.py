#!/usr/bin/env python3
"""Find candidate cross-reference errors in the main body of an English DOCX."""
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
NARRATIVE = re.compile(rf'\b{AUTHORS}\s+\(({YEAR})\)')
PAREN = re.compile(rf'(?:\(|;\s*){AUTHORS},\s*({YEAR})(?=,|;|\))')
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


def check(path):
    with ZipFile(path) as doc:
        body = ET.fromstring(doc.read('word/document.xml')).find(W+'body')
        rels = {}
        if 'word/_rels/document.xml.rels' in doc.namelist():
            rels = {e.get('Id'):e.get('Target','') for e in ET.fromstring(doc.read('word/_rels/document.xml.rels'))
                    if e.get('Type','').endswith('/hyperlink')}
    if body is None:
        raise ValueError('Missing document body')
    captions, mentions, dois = (defaultdict(list) for _ in range(3))
    notes = []
    citations, sources = defaultdict(list), defaultdict(list)
    panel_refs, panels, outside = [], {}, []
    in_list = False
    entries_checked = 0
    for i,p in enumerate(body.iter(W+'p'),1):
        text = ''.join(e.text or '' for e in p.iter(W+'t')).strip()
        style = p.find('./'+W+'pPr/'+W+'pStyle')
        style = style.get(W+'val','').lower() if style is not None else ''
        if text.casefold().rstrip(':') in ('references','bibliography','works cited'):
            in_list = True
            continue
        if style.startswith('heading') or (in_list and re.fullmatch(
                r'appendi(?:x|ces)(?:\s+[a-z]|\s+\d+)?[.:]?',text,re.I)):
            in_list = False
        if style.startswith(('toc','tableoffigures')):
            continue
        if in_list or style in ('bibliography','references','reference'):
            if not text:
                continue
            entries_checked += 1
            author=ENTRY.match(text)
            if author:
                sources[(author[1].casefold(),author[2])].append(i)
            targets = []
            for link in p.iter(W+'hyperlink'):
                target=rels.get(link.get(RID),'')
                targets.append(target)
                shown=''.join(e.text or '' for e in link.iter(W+'t'))
                base=target.split('?',1)[0].split('#',1)[0]
                if DOI.search(shown) and not DOI.search(unquote(base)):
                    notes.append(dict(issue='Visible DOI has a target without a recognisable DOI', paragraphs=[i]))
            visible = {normalise(v) for v in DOI.findall(text)}
            linked = {normalise(v) for url in targets for v in DOI.findall(url.split('?',1)[0].split('#',1)[0])}
            if visible and linked and visible != linked:
                notes.append(dict(issue='DOI text and hyperlink differ', paragraphs=[i]))
            for value in sorted(visible|linked):
                dois[value].append(i)
            continue
        for pattern in (NARRATIVE,PAREN):
            for cite in pattern.finditer(text):
                citations[(cite[1].casefold(),cite[2])].append(i)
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
    if sources and citations:
        for key in sorted(citations.keys() ^ sources.keys()):
            notes.append(dict(issue=('Check citation without a matching reference' if key in citations else 'Check reference without a matching citation'),
                              key=' '.join(key),paragraphs=citations.get(key) or sources[key]))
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
    return dict(scope='English body text and cached fields. Simple first surname and year matches are candidates only. Review linked callouts, panel letters, reference fields and source support manually.',
                linked_callouts_for_review=outside, panel_callouts=panel_refs,
                author_year_candidates=dict(cited_keys=len(citations),reference_keys=len(sources)),
                captions=dict(captions), callouts=dict(mentions), reference_paragraphs=entries_checked,
                distinct_reference_dois=len(dois), review=notes)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('document',type=Path)
    try:
        print(json.dumps(check(ap.parse_args().document),indent=2,ensure_ascii=False))
    except (OSError, KeyError, BadZipFile, ET.ParseError, ValueError) as err:
        ap.error(str(err))
