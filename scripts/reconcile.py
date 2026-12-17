"""Confirm snapshots against the publishers and check continuity of federal IDs."""
from collections import Counter
from html.parser import HTMLParser
import re

from edition import PROVINCES


class SaleTable(HTMLParser):
    """Read the five visible fields of PSPC's public sales table."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self.in_table = False
        self.reading = None

    def handle_starttag(self, tag, attrs):
        if tag == 'table':
            self.in_table = True
        if self.in_table and tag == 'tr':
            self.row = []
        if self.in_table and tag in ('td', 'th'):
            self.reading = []

    def handle_data(self, data):
        if self.reading is not None:
            self.reading.append(data)

    def handle_endtag(self, tag):
        if tag == 'table':
            self.in_table = False
        if self.in_table and tag in ('td', 'th'):
            self.row.append(' '.join(''.join(self.reading).split()))
            self.reading = None
        if self.in_table and tag == 'tr':
            self.rows.append(self.row)


def label(value):
    return ' '.join(re.sub(r'[‐–—-]', ' ', value).casefold().split())


def sale_signature(province, city, address, kind, price):
    # PSPC shortens the CSV label on its public sales page.
    category = {'land (vacant)':'land'}.get(label(kind), label(kind))
    return (label(province), label(city), label(address), category,
            label(price.replace('$','').replace(',','').strip()))


def check_sales(records, page):
    # Do not use the HTML's row numbers, labels or URLs as historical keys.
    table = SaleTable()
    table.feed(page.decode('utf-8-sig'))
    table.close()
    if (not table.rows or table.rows[0] !=
            ['Province/territory','City','Street address','Type of listing','Price']
            or any(len(row)!=5 for row in table.rows)):
        raise ValueError('Unexpected PSPC sale table')
    source = Counter(sale_signature(*row) for row in table.rows[1:])
    exported = Counter(sale_signature(r['province'], r['place'], r['title'], r['use'], r['price'])
                       for r in records)
    if not records or source != exported:
        raise ValueError('Federal sales CSV and PSPC listing table disagree. Check both before archiving.')
    return len(table.rows) - 1


def check_land_bank(doc, index):
    # ArcGIS object IDs are a cross-check within one download only.
    field = index.get('objectIdFieldName')
    if (not field or field != doc.get('objectIdFieldName') or index.get('exceededTransferLimit')
            or not index.get('objectIds')):
        raise ValueError('Incomplete Public Land Bank ID list')
    expected = index['objectIds']
    received = [f['attributes'].get(field) for f in doc['features']]
    if (not all(type(x) is int for x in expected + received)
            or len(expected) != len(set(expected)) or len(received) != len(set(received))
            or set(received) != set(expected)):
        raise ValueError('Public Land Bank features and ID list disagree')
    return len(expected)


def location(row):
    return (row['kind'], PROVINCES[row['province']], label(row['place']),
            label(row.get('address') or row['title']))


def check_keys(old, new):
    # A renamed key with an identical location may be a relisting or a
    # replacement ID. Never infer a link from the address itself.
    departed = {location(old[k]) for k in old.keys() - new.keys()
                if k.startswith(('bank-', 'sale-')) and old[k]['status'] != 'No longer listed'}
    for key in new.keys() - old.keys():
        if key.startswith(('bank-', 'sale-')) and location(new[key]) in departed:
            raise ValueError('Possible federal listing key change for '+key+'. Check source identifiers.')


def check_identity(previous, current):
    """Require review of evidence for a reused key, including an unnumbered site."""
    if location(previous) != location(current) or previous['property'] != current['property']:
        raise ValueError('Federal listing identity changed for '+current['id']+'. Review before merging history.')


def check_prior(rows, status):
    by_id = {row['id']:row for row in rows}
    if (not rows or len(by_id) != len(rows) or len(rows) != status.get('count')
            or not status.get('checks') or status['checks'] != sorted(set(status['checks']))
            or status['checks'][-1] != status.get('retrieved')):
        raise ValueError('Prior edition is incomplete or contains duplicate keys')
    for row in rows:
        if row['id'].startswith(('bank-', 'sale-')):
            states = row.get('history') or []
            dates = [state[0] for state in states]
            if (not states or dates != sorted(dates) or set(dates) - set(status['checks'])
                    or states[-1][1:] != [row['status'], row.get('price') or '']):
                raise ValueError('Prior listing state disagrees with its history for '+row['id'])
    return by_id


def verify_counts(rows, evidence):
    """Recount the published snapshot independently of source parsing."""
    counts = Counter(row['kind'] for row in rows if row['status'] != 'No longer listed')
    if (evidence['sales'] != counts['Federal sale listing']
            or evidence['housing'] != counts['Housing land bank']
            or evidence['provincial'] != counts['Provincial disposal']
            or evidence['input_rows'] != sum(counts.values())
            or evidence['output_rows'] != len(rows)
            or evidence['retained_unlisted'] != len(rows)-sum(counts.values())):
        raise ValueError('Published counts do not reconcile with the source checks')
