"""Collect separately evidenced federal / provincial property records and their dated observations."""
import csv, gzip, io, json, time
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError
from hashlib import sha256
from reconcile import check_sales, check_land_bank, check_identity, check_keys, check_prior, verify_counts
from datetime import date,datetime,timezone
from urllib.parse import urlencode
from edition import ROOT, source, elements, txt, coordinates, save, PROVINCES
SALE='https://donnees-data.tpsgc-pwgsc.gc.ca/br1/bi-rp/bi-rp.csv'
SALE_TABLE='https://www.canada.ca/en/public-services-procurement/services/goods-sale/federal-properties-sale.html'
DFRP='https://map-carte.tbs-sct.gc.ca/dfrp-rbif/oddo/dfrp-rbif.zip'
SERVICE='https://idgsi-rpgdi-arcgis.spac-pspc.gc.ca/gisserver/rest/services/Hosted/Public_Land_Bank/FeatureServer/2'
BANK=SERVICE+'/query?'+urlencode({'where':'1=1','outFields':'*','outSR':'4326','f':'json'})
BANK_IDS=SERVICE+'/query?'+urlencode({'where':'1=1','returnIdsOnly':'true','f':'json'})
NS='https://data.novascotia.ca/api/v3/views/2kw3-tjdw/export.csv'
COUNT_URL = "https://data.novascotia.ca/resource/2kw3-tjdw.json?$select=count(*)"


def expected_rows(raw):
    entry, = json.loads(raw)
    n = str(entry["count"])
    if not n.isascii() or not n.isdecimal() or int(n) <= 0:
        raise ValueError("Invalid Nova Scotia source count")
    return int(n)


def require_complete(actual, expected):
    if expected is not None and actual != expected:
        raise ValueError(f"Nova Scotia CSV incomplete or changed. Expected {expected} rows, received {actual}.")


PAGES=['https://open.canada.ca/data/en/dataset/e7a3accb-d419-4d8a-b612-0a601ba4540c','https://www.canada.ca/en/public-services-procurement/services/infrastructure-buildings/public-lands-homes/bank-mapping-tool.html','https://data.novascotia.ca/d/2kw3-tjdw']
def download(url, name):
    # A failed check must never become a disappearance in the sales history.
    try:
        return source(url, name)
    except HTTPError as exc:
        if exc.code not in {408, 500, 502, 503, 504}:
            raise
    except (TimeoutError, ConnectionError, IncompleteRead, URLError):
        pass
    print(f"Temporary download failure for {name}. Retrying once in 5 seconds.", flush=True)
    time.sleep(5)
    return source(url, name)


def sale_download():
    return download(SALE, 'sale.csv')


def offers(raw, directory):
    rows=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    names=rows.fieldnames or []
    if not names or len(names) != len(set(names)):
        raise ValueError('Missing or repeated federal sale headings')
    def field(row,prefix):
        matches=[s for s in names if s.startswith(prefix)]
        if len(matches)!=1:raise ValueError('Missing or ambiguous property column '+prefix)
        key,=matches
        return (row[key] or '').strip()
    records=[]
    for x in rows:
        if None in x or None in x.values():
            raise ValueError('Incomplete federal sale row')
        code=field(x,'Property-Number')
        if not code:raise ValueError('Listed property lacks identifier')
        records.append({'group':'CA','id':'sale-'+code,'property':code,'title':field(x,'Street-address-Adresse-municipale-eng'),
          'place':field(x,'City-Ville'),'province':field(x,'Province-territory-Province-territoire-eng'),
          'kind':'Federal sale listing','status':'Listed for sale','owner':'Public Services and Procurement Canada',
          'geo':None,'source':PAGES[0],'price':field(x,'Price-Prix'),'priceLabel':'Published asking price (CAD)',
          'description':field(x,'Current-Recent-use-Utilisation-actuelle-récente-eng'),'use':field(x,'Type-listing-Type-inscription-eng')})
    if not records:
        raise ValueError('Empty federal sale export. Verify before marking all properties unlisted.')
    by_id={r['property']:r for r in records}
    if len(by_id) != len(records):
        raise ValueError('Duplicate sale property number')
    found=set()
    for e in elements(directory,{'Property'}):
        r=by_id.get(txt(e,'Property_Number'))
        if not r:continue
        if r['id'] in found:raise ValueError('Ambiguous directory property '+r['id'])
        found.add(r['id'])
        parcels=e.findall('Parcels/Parcel')
        if any(PROVINCES.get(txt(p,'Location/Province_E')) != PROVINCES[r['province']] for p in parcels):
            raise ValueError('Directory province mismatch for '+r['id'])
        positions=[coordinates(txt(p,'Location/Latitude'),txt(p,'Location/Longitude')) for p in parcels]
        positions=[p for p in positions if p]
        if len(positions)==1:r.update(geo=positions[0],position='DFRP parcel reference point')
    return records
def housing(data, index):
    doc=json.loads(data)
    if 'features' not in doc or doc.get('exceededTransferLimit'):raise ValueError('Incomplete federal land bank response')
    check_land_bank(doc,index)
    for f in doc['features']:
        a=f['attributes'];g=f.get('geometry') or {};code=a['uniqueid']
        if (not isinstance(code,str) or not code.strip() or code!=code.strip()
                or a['province_or_territory'] not in PROVINCES
                or not all((a.get(k) or '').strip() for k in ('municipality','status'))
                or not (a.get('address') or a.get('property_name') or '').strip()):
            raise ValueError('Missing or ambiguous Public Land Bank listing identity')
        yield {'group':'CA','id':'bank-'+code,'property':a.get('property_number') or '', 'title':a.get('property_name') or a['address'],
               'address':a.get('address') or '','place':a['municipality'],'province':a['province_or_territory'],
               'kind':'Housing land bank','status':'Land bank · '+a['status'],'owner':a.get('custodian_name') or '',
               'geo':coordinates(g.get('y'),g.get('x')),'position':'Public Land Bank map point','source':PAGES[1],
               'description':'Identified for potential housing development. The project stage comes from the public land bank.'}
def provincial(raw, expected=None):
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
        raise ValueError('Missing or repeated Nova Scotia columns')
    rows=list(reader)
    require_complete(len(rows), expected)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError("Incomplete disposal row")
    for x in rows:
        year,code,place,description=[x[k].strip() for k in ('Fiscal Year','File No.','Location','Description')]
        digest=sha256((year+'|'+code+'|'+place+'|'+description).encode()).hexdigest()[:12]
        yield {'group':'CA','id':'ns-'+digest,'title':description,'place':place,'province':'Nova Scotia',
               'kind':'Provincial disposal','status':'Recorded disposal','owner':'Province of Nova Scotia','geo':None,
               'source':PAGES[2],'year':year,'file':code,'price':x['Contract Price'].strip(),'priceLabel':'Contract price as filed',
               'description':'Nova Scotia public disposal record. The location field identifies a general area. The published table supplies no parcel coordinates.'}
def archive(current, old, today):
    by_id={r['id']:r for r in current}
    if len(by_id)!=len(current):raise ValueError('Duplicate record key')
    check_keys(old,by_id)
    for key,previous in old.items():
        if key in by_id and key.startswith(('sale-','bank-')):
            check_identity(previous,by_id[key])
        if key not in by_id and key.startswith(('sale-','bank-')):
            by_id[key]={**previous,'status':'No longer listed'}
    for key,r in by_id.items():
        if key.startswith('ns-'):continue
        former=old.get(key,{})
        history=list(former.get('history',[]))
        state=[r.get('status'),r.get('price') or '']
        if not history or history[-1][1:]!=state:history.append([today,*state])
        r['history']=history
    return list(by_id.values())
def confirm_sales(records, raw, prior, previous, today):
    """Keep the original table check date when a byte-identical CSV is rechecked."""
    checksum = sha256(raw).hexdigest()
    try:
        page = download(SALE_TABLE, 'sale-list.html')
    except (TimeoutError, URLError) as error:
        if isinstance(error, URLError) and not isinstance(error.reason, TimeoutError):
            raise
        proof = previous['reconciliation']
        checked = proof.get('sale_table_checked')
        if (not checked or proof.get('sale_table') != SALE_TABLE
                or proof.get('sale_csv_sha256') != checksum
                or checked not in previous['checks'] or checked > previous['retrieved']
                or not 0 <= (date.fromisoformat(today) - date.fromisoformat(checked)).days <= 8):
            raise
        # No change in identities or any of the independently checked fields.
        old = {key: row for key, row in prior.items()
               if key.startswith('sale-') and row['status'] == 'Listed for sale'}
        fields = ('property', 'province', 'place', 'title', 'use', 'price')
        if (not records or len(records) != proof['sales'] or len(records) != len(old)
                or set(old) != {row['id'] for row in records}
                or any(row[k] != old[row['id']][k] for row in records for k in fields)):
            raise ValueError('Changed listings require a live check of the PSPC table') from error
        print(f'::warning::PSPC table timed out. The identical federal CSV was verified against it on {checked}.')
        return len(records), dict(sale_table_checked=checked, sale_csv_sha256=checksum, sale_table_retained=True)
    return check_sales(records, page), dict(sale_table_checked=today, sale_csv_sha256=checksum, sale_table_retained=False)


def main():
    historic=ROOT/'data/CA.json.gz'
    status_path=ROOT/'data/status.json'
    previous=json.loads(status_path.read_text())
    prior=check_prior(json.loads(gzip.decompress(historic.read_bytes())), previous)
    raw=sale_download()
    records=offers(raw,download(DFRP,'dfrp.zip'))
    today=datetime.now(timezone.utc).date().isoformat()
    sales,verification=confirm_sales(records,raw,prior,previous,today)
    index=json.loads(download(BANK_IDS,'bank-ids.json'))
    records.extend(housing(download(BANK,'banksites.json'),index))
    expected=expected_rows(download(COUNT_URL,'ns-count.json'))
    records.extend(provincial(download(NS,'ns.csv'),expected))
    sites=len(index['objectIds'])
    if sites<50 or expected<100:
        raise ValueError('Source coverage incomplete')
    checks=sorted(set(previous['checks']+[today]))
    if checks[-1]!=today:raise ValueError('Check date precedes the last successful edition')
    inputs=len(records)
    if inputs!=sales+sites+expected:raise ValueError('Input counts do not reconcile')
    records=archive(records,prior,today)
    evidence={**verification,'sales':sales,'housing':sites,'provincial':expected,'input_rows':inputs,
              'retained_unlisted':len(records)-inputs,'output_rows':len(records),
              'sale_table':SALE_TABLE,'bank_object_ids':BANK_IDS,'provincial_count':COUNT_URL}
    status={'checks':checks,'retrieved':today,'reconciliation':evidence}
    check_prior(records,dict(status,count=len(records)))
    verify_counts(records,evidence)
    save(records,[{'name':n,'url':p,'download':d} for n,p,d in zip(
        ['Federal real estate for sale','Canada Public Land Bank','Nova Scotia real property disposals'],
        PAGES,[SALE,BANK,NS])],status)


if __name__=='__main__':
    main()
