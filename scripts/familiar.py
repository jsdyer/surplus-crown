"""Build selected records from this edition and omit unavailable entries."""
import json
from html import escape as h
from urllib.parse import urlencode


def a(url, label, cls=''):
    return f'<a class="{cls}" href="{h(url)}">{h(label)}</a>'


def gallery(stage, tool):
    data = stage / 'data'
    status = json.loads((data/'status.json').read_text())
    rows = {r['id']:r for g in status['groups'] for r in json.loads((data/(g+'.json')).read_text())}
    picks = json.loads((stage/'familiar.json').read_text())
    if len({p[0] for p in picks}) != len(picks):
        raise ValueError('Duplicate familiar place anchor')
    cards, quick, jumps = [], [], []
    for slug, key, name, story in picks:
        r = rows.get(key)
        if not r:
            continue
        url = '../?' + urlencode(dict(region=r['group'], q=key, id=key)) + '#detail'
        if len(quick)<3:
            quick.append(a('./familiar/#'+slug, name))
        jumps.append(a('#'+slug,name))
        evidence, source, source_label = detail(r,status)
        compare = a(r['atlas']['compare'], 'Compare federal records →', 'evidence') if r.get('atlas') else ''
        cards.append(f"""<article id="{h(slug)}"><small>{h(r['place'])} · {h(r['province'])}</small>
        <h2>{h(name)}</h2>
        <strong>{h(r['title'])}</strong><p>{h(r['status'])}</p>{evidence}
        {a(url,'Open this record →','open-record')}<p>{h(story)}</p>{compare}{a(source,source_label+' ↗','evidence')}</article>""")
    folder = stage/'familiar'
    folder.mkdir()
    title = h(tool['title'])
    canonical = 'https://coolcode.ca'+tool['url']+'familiar/'
    menu = ' · '.join(jumps)
    (folder/'index.html').write_text(f"""<!doctype html><html lang="en-CA"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{HEADING} · {title}</title><meta name="description" content="{INTRO}">
    <link rel="canonical" href="{canonical}"><link rel="stylesheet" href="../style.css?v=lookup29">
    <script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head>
    <body><header><nav><a href="../">← {title}</a><a href="https://coolcode.ca/">CoolCode.ca</a></nav>
    <div class="mast"><h1>{HEADING}</h1></div></header>
    <main><p class="edition">Retrieved {h(status['retrieved'])} · Prices reflect each source’s terms.</p>
    <details class="places"><summary>Jump to a place</summary><p>{menu}</p></details>
    <div class="familiar-grid">{''.join(cards)}</div><p>{LIMIT}</p><p><a href="../">Search the full collection →</a></p></main></body></html>""")
    if not cards:
        return ''
    return ('<div class="familiar-start"><strong>'+a('./familiar/','Explore '+str(len(cards))+' familiar places →')+
            '</strong> '+''.join(quick)+'</div>')

HEADING = 'Familiar places in public land records'
INTRO = 'What do a post office, a former institutional site or a parcel near a highway have to do with housing or land sales? Read the actual listing and its terms.'
LIMIT = 'A housing listing identifies potential. An asking price can differ from the final amount. Nova Scotia disposal entries record past transactions. Open a record for details and any available map point.'


def detail(r,status):
    fields = [r['kind']]
    if r.get('property'):
        fields.append('Property '+r['property'])
    if r.get('file'):
        fields.append('File '+r['file'])
    if r.get('year'):
        fields.append(r['year'])
    info = '<p>'+h(' · '.join(fields))+'</p><p>'+h(r['owner'])+'</p>'
    evidence = ''
    if r.get('address'):
        info += '<p>'+h(r['address'])+'</p>'
    if r.get('price'):
        price = r['price']
        if r['id'].startswith('sale-') and price.isdigit():
            price = '$'+format(int(price),',')
        evidence += '<p class="value">'+h(r.get('priceLabel') or 'Recorded amount')+'<strong>'+h(price)+'</strong></p>'
    if r.get('history'):
        info += '<p>First seen with these terms · '+h(r['history'][-1][0])+'</p>'
    evidence += '<details><summary>File details</summary>'+info+'</details>'
    return evidence,r['source'],'Publisher’s file'
