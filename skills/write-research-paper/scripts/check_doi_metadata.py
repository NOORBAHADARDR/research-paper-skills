#!/usr/bin/env python3
"""Compare id,title,doi CSV rows (optional year,first_author) to Crossref metadata.

Use --records with saved Crossref work JSON, a works response or a list of
records. Only --online contacts Crossref. Supply approved public DOIs only.
Output is a local JSON screen. Verify each publication and its evidence separately.
"""
import argparse
import csv
from datetime import datetime, timezone
import html
from http.client import HTTPException
import json
from pathlib import Path
import re
import time
import unicodedata
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import build_opener, HTTPRedirectHandler, Request


def normalize_doi(value):
    text = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', str(value).strip(), flags=re.I)
    if re.fullmatch(r'10\.[0-9]{4,9}/[^\s?#\\]+', text):
        return text.lower()
    return ''


def normalized_text(text):
    # Keep internal punctuation, digits and signs that might change the meaning.
    plain = re.sub(r'</?(?:i|b|sub|sup|em|strong)>', '', text, flags=re.I)
    return ' '.join(unicodedata.normalize('NFKC', html.unescape(plain)).casefold().split()).rstrip('.')


def records_from(data):
    if isinstance(data, list):
        for item in data:
            yield from records_from(item)
    elif isinstance(data, dict) and 'message' in data:
        yield from records_from(data['message'])
    elif isinstance(data, dict) and isinstance(data.get('items'), list):
        yield from records_from(data['items'])
    elif isinstance(data, dict) and normalize_doi(data.get('DOI')):
        yield data
    else:
        raise ValueError('Expected Crossref JSON records containing DOI fields.')


def local_records(path):
    cache = {}
    for record in records_from(json.loads(path.read_text(encoding='utf-8-sig'))):
        key = normalize_doi(record['DOI'])
        if key in cache and cache[key][0] != record:
            cache[key] = (None, 'Conflicting offline records. Select the correct version.')
        else:
            cache[key] = (record, '')
    return cache


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def public_records(dois):
    # Public singleton pool. No redirects, parallel requests, retries or fallback queries.
    opener = build_opener(NoRedirect)
    cache = {}
    stopped = False
    for doi in dict.fromkeys(dois):
        suffix = doi.split('/', 1)[1]
        # Avoid sending URLs, file paths, query strings and atypical suffixes.
        if not re.fullmatch(r'[a-z0-9][a-z0-9._;():-]*', suffix):
            cache[doi] = (None, 'Outside the online DOI subset. Check locally.')
            continue
        if stopped:
            cache[doi] = (None, 'Skipped after a network or service failure.')
            continue
        url = 'https://api.crossref.org/works/' + quote(doi, safe='/')
        request = Request(url, headers={'User-Agent': 'ResearchPaperSkills/0.2 (DOI lookup)'})
        try:
            with opener.open(request, timeout=10) as response:
                raw = response.read(4_000_001)
            if len(raw) > 4_000_000:
                raise ValueError('Oversize response')
            record, = records_from(json.loads(raw))
            cache[doi] = (record, '')
        except HTTPError as exc:
            cache[doi] = (None, f'Crossref HTTP {exc.code}. Check the issuing body.')
            stopped = exc.code in (403, 429) or exc.code >= 500
            exc.close()
        except (HTTPException, OSError):
            cache[doi] = (None, 'Crossref network failure or timeout.')
            stopped = True
        except ValueError:
            cache[doi] = (None, 'Unreadable or incomplete Crossref response.')
        time.sleep(0.25)
    return cache


def strings(value):
    if isinstance(value, str):
        value = [value]
    return [s.strip() for s in value if isinstance(s, str) and s.strip()] if isinstance(value, list) else []


def compare(row, doi, record, error):
    result = {'id': row['id'], 'doi': doi, 'status': 'unverified', 'issues': []}
    if not record:
        result['issues'].append(error)
        return result
    fields = ('DOI', 'title', 'subtitle', 'type', 'container-title', 'volume', 'issue',
              'page', 'article-number', 'published', 'published-print', 'published-online',
              'issued', 'posted', 'version', 'relation', 'update-to', 'updated-by')
    metadata = result['metadata'] = {k: record[k] for k in fields if k in record}
    authors = record.get('author')
    first = authors[0] if isinstance(authors, list) and authors else {}
    first = first if isinstance(first, dict) else {}
    metadata['first_author'] = first.get('family') or first.get('name')
    years = set()
    for key in ('published', 'published-print', 'published-online', 'issued', 'posted'):
        value = metadata.get(key)
        dates = value.get('date-parts') if isinstance(value, dict) else None
        if isinstance(dates, list) and dates and isinstance(dates[0], list) and dates[0]:
            if re.fullmatch('[0-9]{4}', str(dates[0][0])):
                years.add(str(dates[0][0]))
    titles = strings(record.get('title'))
    subtitles = strings(record.get('subtitle'))
    if titles and subtitles:
        titles.append(titles[0] + ': ' + subtitles[0])
    differences = []
    missing = []
    if normalize_doi(record['DOI']) != doi:
        differences.append('DOI')
    for field, options in [('title', titles), ('first_author', strings(metadata['first_author'])), ('year', years)]:
        expected = normalized_text(row.get(field, ''))
        if not expected and field != 'title':
            continue
        if not options or not expected:
            missing.append(field)
        elif expected not in {normalized_text(text) for text in options}:
            differences.append(field)
    result['status'] = 'mismatch' if differences else 'incomplete' if missing else 'consistent'
    result['issues'] = [f'Different {k}' for k in differences] + [f'Missing {k}' for k in missing]
    for key in ('update-to', 'updated-by', 'relation'):
        if record.get(key):
            result['issues'].append(f'Inspect linked records in {key}')
    return result


def check(path, records=None, online=False):
    if online and records:
        raise ValueError('Choose one source of metadata.')
    with path.open(encoding='utf-8-sig', newline='') as source:
        reader = csv.DictReader(source, strict=True)
        headers = reader.fieldnames or []
        required = {'id', 'title', 'doi'}
        if not required <= set(headers) <= required | {'year', 'first_author'} or len(headers) != len(set(headers)):
            raise ValueError('Expected id,title,doi and optionally year,first_author.')
        rows = list(reader)
    if not rows or any(None in r or None in r.values() or not r['id'].strip() for r in rows):
        raise ValueError('Supply complete CSV rows with non-empty IDs. Use blank cells for missing metadata.')
    keys = [normalize_doi(r['doi']) for r in rows]
    if online:
        cache = public_records(k for k in keys if k)
    else:
        cache = local_records(records) if records else {}
    results = []
    for index, (row, doi) in enumerate(zip(rows, keys), 1):
        reason = 'No saved metadata for this DOI.' if doi else 'Missing or unrecognised DOI.'
        record, error = cache.get(doi, (None, reason))
        results.append({'row': index, **compare(row, doi, record, error)})
    return {
        'scope': ('Crossref metadata comparison only. Publisher deposits may share a source. '
                  'Check publication notices, versions and support for each claim separately. '
                  'A missing record does not establish fabrication.'),
        'mode': 'online' if online else 'offline',
        'checked_at_utc': datetime.now(timezone.utc).isoformat(),
        'rows': results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--records', type=Path, help='saved Crossref JSON')
    mode.add_argument('--online', action='store_true', help='send only screened public DOIs to Crossref')
    args = parser.parse_args()
    try:
        report = check(args.csv, args.records, args.online)
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
