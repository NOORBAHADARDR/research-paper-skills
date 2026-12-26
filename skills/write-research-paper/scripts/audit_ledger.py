#!/usr/bin/env python3
"""Check the consistency of a human- or agent-prepared citation ledger.

Read local JSON, print reconciled counts and optionally create a new, self-contained
HTML report. No network requests, document mutation or automatic support judgements.
"""
import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, keys, context):
    require(isinstance(obj, dict), f'{context} must be an object')
    for k in keys.split():
        require(isinstance(obj.get(k), str) and obj[k].strip(), f'{context} needs {k}')


def items(obj, key):
    value = obj.get(key)
    require(isinstance(value, list), f'Expected a list for {key}')
    return value


def unique(rows, keys, label):
    index = {}
    for row in rows:
        fields(row, 'id ' + keys, label)
        key = row['id']
        require(key == key.strip() and key not in index, f'Duplicate or untrimmed {label} ID {key!r}')
        index[key] = row
    return index


LEVELS = ('complete', 'partial', 'none')
SUPPORT = ('direct', 'partial', 'indirect', 'unsupported', 'contradicted', 'unverified')
ACCESS = ('full text', 'excerpt', 'abstract', 'metadata', 'inaccessible', 'internal')
DECISIONS = ('supported', 'partly supported', 'unsupported', 'contradicted', 'mixed', 'unresolved')


def reconcile(audit):
    fields(audit, 'document scope inventory', 'Audit')
    require(audit['inventory'] in ('complete', 'partial'), 'Use complete or partial for inventory')
    gaps = items(audit, 'gaps')
    require(all(isinstance(g, str) and g.strip() for g in gaps), 'Describe each gap')
    if audit['inventory'] == 'partial':
        require(gaps, 'List missing material for a partial inventory')
    refs = unique(items(audit, 'references'), 'entry identity metadata notices', 'entry')
    require('?' not in refs, 'The ? entry ID is reserved for unmatched markers')
    works = set()
    flags = []
    for key, ref in refs.items():
        require(ref['identity'] in ('confirmed', 'wrong work', 'unresolved'), f'{key} identity')
        if ref['identity'] == 'confirmed':
            fields(ref, 'work record', key)
            works.add(ref['work'])
        else:
            flags.append(f'{key} · {ref["identity"]}')
        if ref['metadata'] != 'consistent':
            flags.append(f'{key} · metadata {ref["metadata"]}')
    history = unique(items(audit, 'history'), 'status reason', 'prior finding')
    for key, entry in history.items():
        require(entry['status'] in ('resolved', 'open', 'removed'), f'{key} resolution')
    units = unique(items(audit, 'units'), 'kind at text', 'unit')
    require(units, 'Supply at least one unit. Use a bibliography screen for metadata alone.')
    claims, groups, occurrences = set(), {}, {}
    linked = set()
    depth, inspections, decisions, basis = Counter(), Counter(), Counter(), Counter()
    missing, unmatched, by_claim = [], set(), {}
    for uid, unit in units.items():
        require(unit['kind'] in ('sentence', 'object'), f'{uid} kind')
        local = items(unit, 'claims')
        require(local, f'{uid} needs a classification, including units requiring no evidence')
        for claim in local:
            fields(claim, 'id claim need decision finding', uid)
            cid = claim['id']
            require(cid not in claims and cid == cid.strip(), f'Duplicate or untrimmed claim ID {cid}')
            claims.add(cid)
            need = claim['need']
            require(need in ('internal', 'external', 'both', 'none'), f'{cid} need')
            checks = items(claim, 'checks')
            decision = claim['decision']
            if need == 'none':
                require(not checks and decision == 'not applicable', f'{cid} has no evidence requirement')
                depth['exempt'] += 1
                by_claim[cid] = 'exempt'
                continue
            require(decision in DECISIONS, f'{cid} decision')
            decisions[decision] += 1
            levels, seen, kinds = [], set(), set()
            for check in checks:
                fields(check, 'type access inspection support evidence', cid)
                kind = check['type']
                require(kind in ('internal', 'external'), f'{cid} check type')
                kinds.add(kind)
                require(type(check.get('uncited',False)) is bool, f'{cid} uncited must be true or false')
                if kind == 'internal' or check.get('uncited'):
                    fields(check, 'source', cid)
                    require(not any(check.get(k) for k in ('ref','occurrence','group','marker')),
                            f'{cid} use an occurrence for a printed citation only')
                else:
                    fields(check, 'occurrence group marker ref', cid)
                    oid, gid, marker, ref = (check[k] for k in ('occurrence','group','marker','ref'))
                    require(oid not in seen, f'{cid} repeats occurrence {oid}')
                    seen.add(oid)
                    require(groups.setdefault(gid, (uid, marker)) == (uid, marker), f'Conflicting group {gid}')
                    pair = (gid, ref)
                    require(occurrences.setdefault(oid, pair) == pair, f'Conflicting occurrence {oid}')
                    if ref == '?':
                        unmatched.add(oid)
                        require(check['support'] == 'unverified', f'{oid} unmatched reference')
                    else:
                        require(ref in refs, f'{cid} unknown entry {ref}. Use ? for an unmatched marker.')
                        linked.add(ref)
                access, level, support = (check[k] for k in ('access','inspection','support'))
                require(level in LEVELS and access in ACCESS and support in SUPPORT, f'{cid} check status')
                require(access != 'internal' or kind == 'internal', f'{cid} internal access')
                if access in ('metadata', 'inaccessible'):
                    require(level == 'none', f'{cid} no substantive evidence inspected')
                elif access in ('abstract', 'excerpt'):
                    require(level != 'complete', f'{cid} label limited access separately')
                if level == 'none':
                    require(support == 'unverified', f'{cid} cannot judge unread evidence')
                else:
                    fields(check, 'locator', cid)
                if level == 'complete':
                    require(support != 'unverified', f'{cid} unresolved evidence needs a limited check')
                levels.append(level)
                inspections[access] += 1
            required = {'internal','external'} if need == 'both' else {need}
            if 'external' in required and not seen and not claim.get('exception'):
                missing.append(cid)
            if required - kinds:
                levels.append('none')
            state = ('complete' if all(v == 'complete' for v in levels) else
                     'none' if all(v == 'none' for v in levels) else 'partial')
            depth[state] += 1
            by_claim[cid] = state
            if state != 'complete':
                basis['limited' if state == 'partial' else 'unchecked'] += 1
            elif any(v['access']=='full text' for v in checks):
                basis['full text'] += 1
            else:
                basis['internal only'] += 1
            if state == 'none':
                require(decision == 'unresolved', f'{cid} cannot judge an unchecked claim')
            if decision == 'supported':
                require(any(c['support'] in ('direct','partial','indirect') for c in checks),
                        f'{cid} supported without supporting evidence')
                require(not any(c['support'] == 'contradicted' for c in checks),
                        f'{cid} preserve conflicting evidence in the claim decision')
            if decision == 'contradicted':
                require(any(c['support']=='contradicted' for c in checks), f'{cid} missing contrary evidence')
            if decision == 'unsupported':
                require(any(c['support']=='unsupported' for c in checks), f'{cid} missing inspected evidence')
            if decision in ('mixed', 'partly supported'):
                require(any(c['support'] in ('direct','partial','indirect') for c in checks),
                        f'{cid} no supporting evidence for this decision')
    if gaps or depth['partial'] or depth['none'] or unmatched:
        fields(audit, 'resume', 'Incomplete checks')
    unused = sorted(set(refs) - linked)
    return {
        'inventory': audit['inventory'], 'sentences': sum(u['kind']=='sentence' for u in units.values()),
        'objects': sum(u['kind']=='object' for u in units.values()),
        'classified_items': len(claims), 'exempt': depth['exempt'],
        'claims_requiring_evidence': len(claims)-depth['exempt'],
        'inspection': {k: depth[k] for k in LEVELS}, 'inspection_by_claim': by_claim, 'decisions': dict(decisions),
        'evidence_basis_by_claim': dict(basis),
        'citation_groups': len(groups), 'citation_uses': len(occurrences),
        'evidence_checks': sum(inspections.values()), 'access_by_check': dict(inspections),
        'bibliography_entries': len(refs), 'identified_works': len(works),
        'entries_without_matched_use_in_scope': unused, 'missing_citations': missing,
        'unmatched_occurrences': sorted(unmatched), 'reference_flags': flags,
        'open_prior_findings': [k for k,h in history.items() if h['status']=='open'],
        'gaps': gaps, 'resume': audit.get('resume',''),
        'limit': 'Counts describe the submitted ledger. Confirm completeness and scientific support independently.'
    }


def table(name, headings, rows):
    def line(values, tag):
        return '<tr>'+''.join(f'<{tag}>{value}</{tag}>' for value in values)+'</tr>'
    if not rows:
        return ''
    return ('<h2>'+escape(name)+'</h2><div class="scroll"><table><thead>'+
            line(headings.split('|'),'th')+'</thead><tbody>'+
            ''.join(line(row,'td') for row in rows)+'</tbody></table></div>')


def show(value):
    if isinstance(value, list):
        return '<br>'.join(escape(str(x)) for x in value) or '—'
    elif isinstance(value, dict):
        value = ' · '.join(f'{k} {v}' for k,v in value.items())
    return escape(str(value)) if value or value == 0 else '—'


def details(row, *keys):
    return '<br>'.join(show(row[k]) for k in keys if row.get(k)) or '—'


def render(audit, result):
    """Render only escaped content. The filter operates on local text."""
    rows, refs, history, findings = [], [], [], []
    anchors = {r['id']: f'entry-{i}' for i,r in enumerate(audit['references'],1)}
    for u in audit['units']:
        for c in u['claims']:
            if c.get('severity') or c.get('remedy') or c['decision'] not in ('supported','not applicable'):
                findings.append([details(c,'severity'),details(u,'at')+' · '+show(c['id']),
                                 details(c,'decision','finding'),details(c,'remedy')])
            for v in c['checks'] or [{}]:
                label = details(v,'marker','group','occurrence','source')
                key = v.get('ref')
                if key in anchors:
                    label += f'<br><a href="#{anchors[key]}">Entry {show(key)}</a>'
                elif key == '?':
                    label += '<br>Unmatched reference'
                rows.append([details(u,'id','at','text'),details(c,'id','claim','need','exception'),
                             label,
                             details(v,'access','inspection','locator'),details(v,'support','evidence'),
                             details(c,'decision','finding','severity','remedy')+
                             '<br><small>Inspection · '+result['inspection_by_claim'][c['id']]+'</small>'])
    for r in audit['references']:
        link = r.get('url','')
        if link and link.startswith('https://') and urlsplit(link).hostname:
            link = '<a rel="noreferrer" href="'+escape(link)+'">Source</a>'
        else:
            link = show(link)
        anchor = anchors[r['id']]
        refs.append([f'<span id="{anchor}">'+details(r,'id','entry')+'</span>',details(r,'work','record','version'),details(r,'identity','metadata','target'),
                     details(r,'notices','search','checked'),link])
    for h in audit['history']:
        history.append([details(h,'id'),details(h,'was'),details(h,'now'),details(h,'status','reason')])
    findings.sort(key=lambda row: {'critical':0,'major':1,'minor':2}.get(row[0].lower(),3))
    return '\n'.join(['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Citation audit</title><style>
body{font:16px/1.5 system-ui,sans-serif;color:#173249;background:#f5f8f9;margin:3% auto;width:94%;max-width:1400px}
h1,h2{line-height:1.2}h2{margin-top:2rem;color:#085953}input{width:min(72%,32em);font:inherit;padding:.45em}
.scroll{overflow:auto}table{border-collapse:collapse;background:white;width:100%;font-size:.92rem}
th,td{min-width:8em;text-align:left;vertical-align:top;padding:.75em;border-bottom:1px solid #d5e1e6;overflow-wrap:anywhere}
th{color:white;background:#154859}tr:nth-child(even){background:#eef5f6}a{color:#005b67}
span:target{background:#fff0ad}small{font-weight:bold;color:#185861}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(205px,1fr));gap:.5em}dl div{background:white;padding:.6em;overflow-wrap:anywhere}
dt{font-size:.83rem;color:#37596b}dd{margin:0;font-weight:600}@media print{.filter{display:none}.scroll{overflow:visible}td,th{min-width:0;font-size:8pt}}
</style><body><main><h1>Citation audit</h1>''',
            '<p>'+details(audit,'document','scope','assessment','methods')+'</p>',
            '<p>'+details(result,'limit')+'</p>',
            '<p class="filter"><label>Filter tables <input type="search" id="q" placeholder="Claim, source ID, location or finding"></label> Totals always cover the full record.</p>',
            table('Findings','Severity|Location|Judgement|Suggested repair',findings),
            '<h2>Coverage</h2><dl>'+''.join('<div><dt>'+escape(k.replace('_',' ').capitalize())+'</dt><dd>'+show(v)+'</dd></div>' for k,v in result.items() if k not in ('limit','inspection_by_claim'))+'</dl>',
            table('Claims and evidence','Location and wording|Claim|Citation or source|Inspection|Evidence|Claim decision',rows),
            table('Bibliography','Original entry|Work and version|Identity and metadata|Notices and search|Link',refs),
            table('Prior findings','ID|Previous label|Current label|Resolution',history),
            '''</main><script>
document.getElementById('q').addEventListener('input',function(){
 const term=this.value.toLowerCase().trim()
 for(const row of document.querySelectorAll('tbody tr')) row.hidden=!row.textContent.toLowerCase().includes(term)
})
for(const a of document.querySelectorAll('a[href^="#entry-"]')) a.addEventListener('click',function(){
 const q=document.getElementById('q')
 q.value=''
 q.dispatchEvent(new Event('input'))
})
</script></body></html>'''])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('record', type=Path)
    p.add_argument('--html', type=Path, help='new .html file, never overwrite an existing report')
    args = p.parse_args()
    try:
        data = json.loads(args.record.read_text(encoding='utf-8-sig'))
        result = reconcile(data)
        if args.html:
            require(args.html.suffix.lower()=='.html', 'Use a new .html destination')
            content = render(data, result)
            with args.html.open('x', encoding='utf-8') as fp:
                fp.write(content)
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except (OSError, ValueError, TypeError, AttributeError) as err:
        p.error(str(err))


if __name__=='__main__':
    main()
