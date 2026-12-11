from pathlib import Path
import html, json, shutil, re, subprocess, sys
from datetime import date
import qrcode
from play_links import PLAIN as PLAY, campaign_for_route, play_url, qr_url
from xml.etree import ElementTree as ET

ROOT = Path(__file__).parent
OUT = ROOT / 'dist'
ORIGIN = 'https://alvento.uk/nullkey'
PRIVACY = 'https://alvento.uk/nullkey/privacy/'
GA4 = '<script async src="https://www.googletagmanager.com/gtag/js?id=G-XBMBRD8E00"></script><script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag("js",new Date());gtag("consent","default",{analytics_storage:(function(){try{return localStorage.getItem("alvento_consent")==="granted"?"granted":"denied";}catch(e){return "denied";}})()});gtag("config","G-XBMBRD8E00");</script>'
release = json.loads((ROOT / 'content/release.json').read_text())
META = json.loads((ROOT / 'content/guide-metadata.json').read_text())
GUIDE_LINKS = json.loads((ROOT / 'content/guide-links.json').read_text())
GUIDE_DATES = json.loads((ROOT / 'content/guide-dates.json').read_text())
# Generate the static QR for the Play listing with its QR-specific campaign.
qrcode.make(qr_url(), box_size=10, border=4).save(ROOT / 'assets/play-qr.png')
# Only generated output is replaced. Legal and brand review drafts remain in source.
if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir()
for source in (ROOT / 'assets').iterdir():
    if source.is_dir(): shutil.copytree(source, OUT / source.name)
    else: shutil.copyfile(source, OUT / source.name)

# Plain-type pass (7 November 2026): no eyebrow labels, and headings carry no italic
# accent words or end full stops. Sentences inside one heading are joined with a comma.
PROPER = {'I','AI','NullKey','Alvento','Android','Google','Play'}
def _join(m):
    word = m.group(2)
    return m.group(1) + ', ' + (word if word in PROPER or (len(word) > 1 and word.isupper()) else word[0].lower() + word[1:])
def _plain_heading(inner):
    inner = re.sub(r'</?(em|i)>', '', inner)
    inner = re.sub(r'\.(\s*<br\s*/?>)', r'\1', inner)
    inner = re.sub(r"([a-z’'\)”])\. (?=[A-Z])([A-Za-z’']+)", _join, inner)
    return re.sub(r'\.((?:\s|</?[a-z]+[^>]*>)*)$', r'\1', inner)
def plain(document):
    document = re.sub(r'<span class="eyebrow">(?:<span class="status-dot"></span>)?[^<]*</span>', '', document)
    return re.sub(r'(<h([1-3])\b[^>]*>)(.*?)(</h\2>)', lambda m: m.group(1) + _plain_heading(m.group(3)) + m.group(4), document, flags=re.S)
def esc(value): return html.escape(str(value), quote=True)
def a(url, text, cls=''): return f'<a href="{esc(url)}" class="{cls}">{text}</a>'
def play_badge(compact=False):
    cls = 'play-badge compact' if compact else 'play-badge'
    return f'<a href="{PLAY}" class="{cls}" aria-label="Get NullKey on Google Play"><img src="/google-play-badge.png" width="646" height="250" alt="Get it on Google Play"></a>'
APPSTORE = 'https://apps.apple.com/gb/app/nullkey-private-vault/id6834370662'
def appstore_badge():
    return f'<a href="{APPSTORE}" class="appstore-badge" rel="noopener" aria-label="Download NullKey on the App Store"><img src="/app-store-badge.svg" width="120" height="40" alt="Download on the App Store"></a>'
def store_badges():
    return '<div class="store-badges">'+play_badge()+appstore_badge()+'</div>'
def play_text(label, cls=''):
    return f'<a href="{PLAY}" class="{cls}" aria-label="{esc(label)}, opens Google Play">{esc(label)}</a>'
def mid_guide_cta():
    return ('<aside class="guide-cta" data-cta="mid"><h2>Try NullKey free on Android</h2>'
      '<p>Keep up to 30 items free, without an account. Android 12L or later is required. An optional one-time unlock is available.</p>'
      '<div class="guide-cta-actions">'+play_text('Get NullKey on Google Play','button')+a('/','See how it works','text-link')+'</div></aside>')
def guide_end_cta():
    return ('<div class="guide-download"><div>'+store_badges()+'<p>'+play_text('Download NullKey from Google Play')+'</p></div>'
      '<div class="guide-qr"><p>Open Google Play on your phone</p><img src="/play-qr.png" width="128" height="128" alt="" loading="lazy"></div></div>')
def simple_play_cta():
    return '<p class="product-download">'+play_text('Download NullKey from Google Play')+'</p>'
def hub_cta():
    return '<div class="hub-download">'+play_text('Get NullKey on Google Play','button')+store_badges()+'</div>'
def nav(route):
    product_links = ''.join(a(url,label, 'active' if route==url else '') for url,label in [('/#how-it-works','Overview'),('/features/','Features'),('/security/','Security'),('/guides/','Guides'),('/availability/','Download')])+play_badge(compact=True)
    return '<a class="skip" href="#main">Skip to content</a><div class="wrap product-bar">'+a('/','<img src="/mark.svg" width="28" height="28" alt="">NullKey <span>An Alvento product</span>','product-identity')+'<nav aria-label="NullKey navigation">'+product_links+'</nav></div>'
footer = '<footer class="alvento-footer"><div class="wrap"><div class="footer-top"><div>'+a('https://alvento.uk/','alvento<span>.</span>','alvento-logo')+'<p>NullKey. An Alvento product.</p></div><nav aria-label="Footer navigation">'+''.join(a(url,label) for url,label in [('/availability/','Download & compatibility'),('/features/','Features'),('/security/','Security'),(PRIVACY,'App privacy policy'),('/terms/','Terms of use'),('/about/','Product support'),('https://alvento.uk/case-studies/','More from Alvento'),('https://alvento.uk/privacy/','Website privacy')])+'</nav></div><div class="footer-bottom"><span>© 2026 Alvento Ltd. Company No. 16394298. United Kingdom.</span>'+a('https://alvento.uk/','alvento.uk')+' '+a(PLAY,'Get NullKey on Google Play')+' '+a(APPSTORE,'Get NullKey on the App Store')+'</div></div></footer>'
routes = []
def page(route, title, description, body, structured=None, compact_title=False):
    routes.append(route)
    target = OUT / route.strip('/') / 'index.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    url = ORIGIN + route
    metadata = META.get(route.strip('/'), {})
    title = metadata.get('title', title)
    description = metadata.get('description', description)
    # Keep the full <title> within 60 characters: use the first suffix that fits, else none.
    title_suffix = next((x for x in ((' | NullKey', '') if compact_title else (' | NullKey by Alvento', ' | NullKey', '')) if len(title + x) <= 60), '')
    document = f'''<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title+title_suffix)}</title><meta name="description" content="{esc(description)}"><meta name="robots" content="index,follow"><link rel="canonical" href="{url}"><meta name="theme-color" content="#090a06"><meta property="og:title" content="{esc(title)} | NullKey"><meta property="og:description" content="{esc(description)}"><meta property="og:type" content="website"><meta property="og:url" content="{url}"><meta property="og:image" content="{ORIGIN}/nk-og-1200x630.jpg"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image"><link rel="icon" type="image/svg+xml" href="/mark.svg"><link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="preload" as="style" href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&amp;family=DM+Sans:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;500&amp;display=swap" onload="this.onload=null;this.rel='stylesheet'"><noscript><link href="https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&amp;family=DM+Sans:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;500&amp;display=swap" rel="stylesheet"></noscript><link rel="stylesheet" href="/style.css"><script src="/site.js" defer></script></head><body>{nav(route)}<main id="main" tabindex="-1" class="wrap">{body}</main>{footer}</body></html>'''
    document = re.sub(r'(href|src)="/(?!/)', r'\1="/nullkey/', document)
    destination = esc(play_url(campaign_for_route(route)))
    document = document.replace('href="'+PLAY+'"', 'href="'+destination+'" rel="noopener"')
    # Site-wide GA4 + consent banner, added after the /nullkey/ path rewrite so the root script path survives.
    document = document.replace('</head>', GA4 + '</head>', 1).replace('</body>', '<script defer src="/consent-banner.js"></script></body>', 1)
    if structured:
        data=json.dumps(structured, ensure_ascii=False).replace('<', '\\u003c')
        document=document.replace('</head>', '<script type="application/ld+json">'+data+'</script></head>', 1)
    target.write_text(plain(document))
def head(label,title,intro): return f'<div class="page-head"><span class="eyebrow">{label}</span><h1>{title}</h1><p class="lead">{intro}</p></div>'
def art(name):
    return f'<figure class="nk-art"><img src="/art/{name}-1200.webp" srcset="/nullkey/art/{name}-1200.webp 1200w, /nullkey/art/{name}-1800.webp 1800w" sizes="(min-width: 1200px) 1120px, 100vw" width="1200" height="675" alt="" fetchpriority="high"></figure>'
GUIDE_ART={'store-private-documents-android':'nk-documents','hidden-folder-vs-encrypted-vault':'nk-hidden-vs-vault','backup-offline-vault':'nk-backup-offline','before-deleting-originals':'nk-originals','recovery-key-vs-backup':'nk-recovery-vs-backup','vault-without-account':'nk-no-account','private-photos-android':'nk-private-photos','restore-nullkey-backup-new-phone':'nk-restore'}
def article(title,intro,sections,label='NullKey / explained',hero=None,guide_cta=False):
    body=''.join(f'<section id="section-{i}"><h2>{h}</h2>{p}</section>'+ (mid_guide_cta() if guide_cta and i==1 else '') for i,(h,p) in enumerate(sections))
    toc='<aside class="contents" aria-label="On this page"><strong>On this page</strong>'+''.join(a(f'#section-{i}',h) for i,(h,p) in enumerate(sections))+'</aside>'
    return head(label,title,intro)+(art(hero) if hero else '')+f'<div class="article-layout"><article>{body}</article>{toc}</div>'
def faq(q,answer): return f'<details><summary>{q}</summary><p>{answer}</p></details>'
def guides_cards(items): return ''.join(f'<a class="guide" href="/guides/{slug}/"><span class="eyebrow">Practical guide</span><h3>{esc(title)}</h3><p>{esc(desc)}</p><span class="read">Read guide</span></a>' for slug,title,desc,_ in items)

guides=json.loads((ROOT/'content/guides.json').read_text())
CLUSTERS={
 'protect-photos':('Private photos','Explore ways to organise and protect private photos.'),
 'documents':('Private documents','Consider where private documents and readable copies are kept.'),
 'encryption':('Encryption and access','Understand access, encryption and the limits of each approach.'),
 'backup':('Backups and recovery','Plan how to keep copies and recover access.'),
 'devices':('Phones and devices','Consider privacy when using or changing a phone.')}
LEGACY_CLUSTERS={'store-private-documents-android':'documents','hidden-folder-vs-encrypted-vault':'encryption','backup-offline-vault':'backup','before-deleting-originals':'documents','recovery-key-vs-backup':'backup','vault-without-account':'encryption','private-photos-android':'protect-photos','restore-nullkey-backup-new-phone':'devices'}
CLUSTER_ART={'protect-photos':'nk-private-photos','documents':'nk-documents','encryption':'nk-home','backup':'nk-backup-offline','devices':'nk-no-account'}
new_guides=[]
for path in sorted((ROOT/'content/guides').glob('*.json')):
    g=json.loads(path.read_text(encoding='utf-8'))
    if path.stem != g['slug'] or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',g['slug']): raise ValueError(f'Invalid guide slug: {path}')
    if g['cluster'] not in CLUSTERS: raise ValueError(f'Invalid cluster: {path}')
    date.fromisoformat(g['reviewed'])
    new_guides.append(g)
guide_titles={g[0]:g[1] for g in guides}
for g in new_guides:
    if g['slug'] in guide_titles: raise ValueError('Duplicate guide: '+g['slug'])
    guide_titles[g['slug']]=g['title']
for g in new_guides:
    for related in g['related']:
        if related not in guide_titles or related == g['slug']: raise ValueError(f"Invalid related guide {related} in {g['slug']}")
def reviewed_links(key):
    slugs=GUIDE_LINKS.get(key,[])
    if not 2 <= len(slugs) <= 4 or len(slugs)!=len(set(slugs)):
        raise ValueError('Related guide mapping must have 2 to 4 unique links: '+key)
    return '<section class="section"><h2>Related guides</h2><ul>'+''.join('<li>'+a('/guides/'+slug+'/',esc(guide_titles[slug]))+'</li>' for slug in slugs)+'</ul></section>'
def date_label(value):
    d=date.fromisoformat(value)
    return f'{d.day} {d:%B %Y}'
def _optional_json(name):
    path=ROOT/'content'/name
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
SOURCE_WHITELIST={x['url']:x['title'] for x in _optional_json('source-whitelist.json') or []} if isinstance(_optional_json('source-whitelist.json'),list) else {}
GUIDE_SOURCES=_optional_json('guide-sources.json')
LEGACY_FAQ=_optional_json('guide-faq-legacy.json')
for _slug,_items in GUIDE_SOURCES.items():
    if _slug not in guide_titles: raise ValueError('Sources for unknown guide: '+_slug)
    if len(_items)>3: raise ValueError('More than 3 sources: '+_slug)
    for _x in _items:
        if SOURCE_WHITELIST.get(_x['url'])!=_x['title']: raise ValueError('Source not in whitelist or title mismatch: '+_slug+' '+_x['url'])
for _slug,_items in LEGACY_FAQ.items():
    if _slug not in {g[0] for g in guides}: raise ValueError('FAQ for unknown legacy guide: '+_slug)
    if len(_items)!=3 or any(not f.get('q','').endswith('?') or not f.get('a') for f in _items): raise ValueError('Legacy FAQ must be 3 questions with answers: '+_slug)
def sources_block(slug):
    items=GUIDE_SOURCES.get(slug,[])
    if not items: return ''
    return '<section class="section sources"><h2>Sources and further reading</h2><p>Independent references for general points in this guide.</p><ul>'+''.join('<li><a href="'+esc(x['url'])+'" rel="noopener">'+esc(x['title'])+'</a></li>' for x in items)+'</ul></section>'
def legacy_extras(slug):
    out=''
    if LEGACY_FAQ.get(slug): out+='<section class="section faq"><h2>Frequently asked questions</h2>'+''.join(faq(esc(f['q']),esc(f['a'])) for f in LEGACY_FAQ[slug])+'</section>'
    return out+sources_block(slug)
def breadcrumb(title):
    return '<nav aria-label="Breadcrumb"><a href="/guides/">Guides</a> / <span aria-current="page">'+esc(title)+'</span></nav>'
def guide_schema(slug,title,reviewed,published=None):
    url=ORIGIN+'/guides/'+slug+'/'
    article_data={'@type':'Article','headline':title,'author':{'@type':'Organization','name':'Alvento Ltd','url':'https://alvento.uk/'},'publisher':{'@type':'Organization','name':'Alvento Ltd','url':'https://alvento.uk/'},'dateModified':reviewed,'mainEntityOfPage':url}
    if published: article_data['datePublished']=published
    return {'@context':'https://schema.org','@graph':[
      article_data,
      {'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Guides','item':ORIGIN+'/guides/'},{'@type':'ListItem','position':2,'name':title,'item':url}]}]}

# Actual product screens are copied from the app's approved synthetic-data captures.
shots=json.loads((ROOT/'content/screenshots.json').read_text())
hero_image = f'<img class="app-screen" src="/screenshots/{shots[0][0]}" width="{shots[0][3]}" height="{shots[0][4]}" alt="{esc(shots[0][2])}" fetchpriority="high">'
hero=f'''<section class="hero"><div class="hero-copy"><span class="eyebrow"><span class="status-dot"></span> Offline vault / Android</span><h1>Your files.<br>Your keys.<br><em>Not ours.</em></h1><p class="lead">NullKey is an offline encrypted vault for Android and iPhone. Keep private notes, documents and photos on your phone. No account. No ads. No developer server.</p><div class="actions">{store_badges()}</div><p class="hero-link">{a('#how-it-works','See how it works','text-link')}</p></div><figure class="hero-product"><div class="product-label"><span>NULLKEY / ON YOUR DEVICE</span><img src="/mark.svg" width="29" height="29" alt=""></div>{hero_image}<figcaption>Real app interface · Sample data</figcaption></figure></section>'''
features='''<div class="trust-strip"><span>Encrypted on your phone</span><span>No account to create</span><span>You hold the recovery key</span></div>
<section class="section" id="how-it-works"><div class="section-heading"><span class="eyebrow">A place for your private things</span><h2>A small routine.<br>A little more privacy.</h2></div><div class="steps"><div><span class="number">01</span><h3>Make it yours.</h3><p>Create a vault with a passphrase. Save your recovery key somewhere separate from your phone.</p></div><div><span class="number">02</span><h3>Bring your files in.</h3><p>Write a private note, or import documents, photos and other files with Android’s picker. Search names inside your unlocked vault.</p></div><div><span class="number">03</span><h3>Keep a way back.</h3><p>Create and verify an encrypted backup. Keep a separate copy and the secret that unlocks it.</p></div></div><p class="note">Importing keeps originals by default. <a href="/guides/before-deleting-originals/">Understand your copies before deleting anything.</a></p></section>'''
demo='''<section class="section demo" id="demo"><div class="section-heading"><span class="eyebrow">See it working</span><h2>Under a minute.<br>The whole routine.</h2><p class="lead">Create a vault, keep a note, add a document and a photo, lock and unlock it, then make an encrypted backup.</p></div><figure class="demo-video"><video class="demo-player" controls muted loop playsinline preload="metadata" poster="/nullkey/demo/nullkey-demo-mockup-landscape-poster.jpg" data-poster-portrait="/nullkey/demo/nullkey-demo-mockup-portrait-poster.jpg" aria-label="NullKey demo: creating a vault, adding a note, a document and a photo, locking and unlocking, and making an encrypted backup"><source src="/demo/nullkey-demo-mockup-portrait.mp4" type="video/mp4" media="(max-width: 780px)"><source src="/demo/nullkey-demo-mockup-landscape.mp4" type="video/mp4"></video><figcaption>The real app, recorded with sample content. No sound; captions are in the video.</figcaption></figure></section>'''
records='''<section class="section" id="notes-and-documents"><div class="section-heading"><span class="eyebrow">Notes and documents</span><h2>The details you need<br>when it matters.</h2><p class="lead">Write a private note or import a document, and keep it encrypted on your phone, with no account.</p></div><div class="steps"><div><h3>Letters and records.</h3><p>Medical letters, test results, prescriptions and appointment details, together in a place only you can open.</p></div><div><h3>Everyday paperwork.</h3><p>Insurance and policy numbers, tenancy and contract copies, and scans of a passport or ID.</p></div><div><h3>Small facts, close at hand.</h3><p>Allergies, medication lists, reference numbers and other short notes you want private but findable.</p></div></div><p class="note">Photos and notes open inside NullKey. PDFs, videos and other files are stored encrypted, and you open them by exporting a readable copy, which sits outside the vault’s protection. NullKey is not a medical record system and makes no claim about healthcare rules. Keep another copy of anything you cannot replace.</p></section>'''
gallery='<section class="section"><div class="section-heading"><span class="eyebrow">Inside NullKey</span><h2>Private things.<br>One familiar place.</h2><p class="lead">Notes, documents and photos, with the same simple routine.</p></div><div class="screen-gallery">'+''.join(f'<figure><img src="/screenshots/{filename}" width="{width}" height="{height}" alt="{esc(alt)}" loading="lazy"><figcaption><strong>{esc(label)}</strong></figcaption></figure>' for filename,label,alt,width,height in shots[1:])+'</div><p class="note">'+esc(release['screenshot_note'])+'</p></section>'
security_home='''<section class="section split"><div><span class="eyebrow">Private from us, too</span><h2>We don’t keep<br>a spare key.</h2><p class="lead">Your passphrase and recovery key unlock your vault. Alvento receives neither your vault contents nor its decryption keys.</p><a class="text-link" href="/security/">Read the security model</a></div><div class="detail-list"><div><h3>Local encryption.</h3><p>AES-256-GCM protects stored contents. Argon2id derives a key from your passphrase. The current app has no internet permission.</p></div><div><h3>Your choice of unlock.</h3><p>Use your passphrase, or enable supported biometric, phone screen-lock or in-app pattern unlock. A pattern is a convenience, with weaker protection.</p></div><div><h3>A backup you can check.</h3><p>NullKey checks the exported archive, encrypted items and thumbnails against your vault. Restore into an empty vault with the backup’s passphrase or recovery key.</p></div></div></section>'''
pricing='''<section class="section pricing" id="pricing"><div><span class="eyebrow">A clear price</span><h2>Free to start.<br>Pay once to keep going.</h2><p class="lead">Keep up to 30 photos, files and notes free. Pay once for no limit, with no subscription.</p></div><div><h3>One payment. No subscription.</h3><p>NullKey Unlimited is an optional one-time purchase in Google Play or the App Store that removes the 30-item free limit. Existing items, editing, export, backup and restore stay free, whether or not you buy.</p><p>Google Play or the App Store shows the final price and terms for your country before you pay, and handles refunds.</p><a href="/availability/#pricing">Read the pricing details</a></div></section>'''
faqs=faq('Can I download NullKey now?','Yes. <a href="'+PLAY+'">Get NullKey on Google Play</a> (Android 12L or later) or <a href="'+APPSTORE+'">on the App Store</a> (iOS 17 or later, iPhone and iPad).')+faq('Can Alvento read my private files?','The app sends no vault contents or decryption keys to Alvento. Your phone decrypts them when you unlock. A compromised or unlocked phone remains a risk.')+faq('What if I forget my passphrase?','A saved recovery key can open an existing vault. If the phone or files are gone, you also need a backup. Losing both secrets means we cannot reset your access.')+faq('Does importing delete the originals?','No, not by default. Optional original removal checks eligible local files first. Android asks before supported photos and videos go to trash; other supported documents may be deleted permanently. Other copies can remain.')+faq('Which phones does it work on?','NullKey requires Android 12L or later, or iOS 17 or later on iPhone and iPad. Biometric and hardware-backed unlock options depend on the device. The app has no in-app video or PDF viewer; readable exports open outside the vault’s protection.')+faq('What can I keep in notes and documents?','Anything you would rather not leave in your gallery or a general notes app: medical letters and test results, insurance and policy details, contract copies, ID scans and short private notes. Notes and photos open inside NullKey. Other files are stored encrypted, and you open them by exporting a readable copy. NullKey is not a medical record system, so keep another copy of anything you cannot replace.')
closing='<section class="closing closing-art"><div class="closing-copy"><h2>Your files. Your keys. Not ours.</h2><p>Make privacy a habit.</p>'+store_badges()+'</div><img class="closing-bg" src="/art/nk-share-1200.webp" srcset="/nullkey/art/nk-share-1200.webp 1200w, /nullkey/art/nk-share-1800.webp 1800w" sizes="(min-width: 1232px) 1152px, 100vw" width="1200" height="632" alt="" loading="lazy"></section>'
page('/','Private notes, documents & photos. Offline.','NullKey is an offline encrypted vault for Android and iPhone. Free for up to 30 items. No account, no ads, and no developer server.',hero+features+demo+records+gallery+security_home+pricing+'<section class="section split"><div><span class="eyebrow">Before you start</span><h2>Straight answers.</h2></div><div class="faq">'+faqs+'</div></section><section class="section"><div class="section-heading"><span class="eyebrow">Practical privacy</span><h2>Know what you’re keeping.</h2></div><div class="guide-grid">'+guides_cards([guides[2],guides[3],guides[4]])+'</div></section>'+closing)

availability=head('Download','Your vault, ready to install.','Download NullKey from Google Play or the App Store, check device compatibility and plan a safe backup before moving data.')+f'''<div class="release-band"><span class="status-dot"></span><strong>Android {esc(release['version'])} on Google Play · iPhone and iPad on the App Store</strong><span>Google Play checked {esc(release['checked_date'])} · App Store checked 11 December 2026</span></div><div class="availability-grid"><section><span class="eyebrow">Install</span><h2>Get NullKey.</h2><p>NullKey is free to download and free to use for up to 30 items. An optional one-time purchase removes that limit.</p>{store_badges()}{simple_play_cta()}<p class="note">The listing opens in Google Play. Confirm the publisher is Alvento Ltd and package is <code>uk.alvento.nullkeyapp</code>.</p></section><section><span class="eyebrow">Compatibility</span><h2>Android 12L or later, or iOS 17 or later.</h2><p>Google Play lists Android 12L (API 32) or later as the requirement. Optional biometric and hardware-backed unlock features depend on your device.</p><p>On iPhone and iPad, the App Store lists iOS 17 or later as the requirement.</p><p>Start with sample files. Create an encrypted backup and practise restoring it into a separate empty vault before relying on NullKey for important data.</p></section></div><section class="section" id="pricing"><span class="eyebrow">Pricing</span><h2>Free to start. One payment for no limit.</h2><p>NullKey is free for up to 30 photos, files and notes. NullKey Unlimited is a one-time purchase in Google Play or the App Store that removes the limit. The store shows the price for your country before you buy. There is no subscription.</p><p>Existing items, editing, export, backup and restore stay free, including a vault that already holds more than 30 items. The purchase belongs to the store account that bought it. Buying or restoring it needs Google Play or the App Store and an internet connection, while your vault itself stays offline. The store handles refunds under its own policy.</p></section><section class="section"><h2>Moving from an older NullKey or Cellar app?</h2><p>Earlier versions used different Android package IDs, including <code>uk.alvento.cellar</code> and <code>uk.alvento.nullkey</code>. They install separately from the current Play app, <code>uk.alvento.nullkeyapp</code>; installing the Play app does not move the old vault automatically. Backup compatibility across these earlier versions has not been verified here.</p><ol><li>Keep the old app and its data in place. Do not uninstall it or clear its storage.</li><li>In the old app, make a backup and use its verification step if available. Keep the matching passphrase or recovery key separately.</li><li>Before relying on a transfer, contact support with the old and new app versions (never send a backup or secret) to confirm the supported restore path.</li><li>If a restore is supported, restore into a separate, empty vault and check several files before changing or removing anything.</li></ol><p><strong>Keep the original app and an independent backup until you have verified a usable restored copy.</strong> A recovery key unlocks data; it does not replace a backup.</p>{play_badge()}</section>'''
page('/availability/','Download NullKey for Android and iPhone','Get NullKey on Google Play (Android 12L or later) or the App Store (iOS 17 or later). Free for up to 30 items, with an optional one-time unlock.',availability)

security=[
('Who holds the keys','<p>Your phone creates and uses the vault’s keys. Alvento does not receive your vault contents, passphrase, recovery key or decryption keys. There is no account reset or provider-held copy of your vault.</p><p>“Your keys” here describes key custody, not a claim to hide every trace of a file. While unlocked, Android and the app process readable data.</p>'),
('How encryption works','<p>Argon2id derives a wrapping key from your passphrase, using a random salt and 64 MiB of memory. It protects a random 256-bit vault master key. Each item has a separate random key wrapped by that master key.</p><p>Contents use Tink’s AES-GCM-HKDF streaming encryption with AES-256-GCM. The index and key wrappers use authenticated AES-GCM; thumbnails are encrypted using keys derived from item keys. Authenticated encryption detects tampering and truncation.</p><p>Changing a passphrase rewraps the same vault key. It does not change old backups or stop someone with an old secret and old vault files deriving that key from those copies.</p>'),
('On-device storage and network access','<p>The public 0.5.3 app declares no INTERNET permission, has no account or ads, and uses no developer server. It declares Google Play’s billing permission so you can buy the optional unlock, and Google Play handles the payment. Android cloud backup and device-transfer backup are disabled for its data.</p><p>A provider you choose in Android’s document picker can upload a backup under its own terms. A readable export is outside the vault’s protection. Opening a website uses your browser’s network access.</p><p>Buying or restoring the unlock needs Google Play and an internet connection. Your vault itself works offline.</p>'),
('Unlock methods','<p>Your passphrase and recovery key remain the root secrets. Optional biometric unlock uses Android’s strong-biometric authentication and a Keystore-wrapped key. Phone screen-lock and in-app pattern unlock are also available on supported devices; release builds require hardware protection for those methods.</p><p>Anyone who knows your phone’s PIN, pattern or password can open NullKey if phone screen-lock unlock is enabled. An in-app pattern is weaker than a passphrase or biometric authentication. Five wrong patterns disable that method; your passphrase still works.</p><p>Screen-lock and pattern unlock pause after an app update or seven days without typing the passphrase. Restoring a backup turns all optional unlock methods off until you enable them again.</p>'),
('Recovery and backups','<p>A recovery key opens existing encrypted data. A backup preserves a separate copy. After losing a phone, you need both the backup and a passphrase or recovery key valid for it.</p><p>Backup verification rereads the archive, authenticates the index, every encrypted item segment and every thumbnail, and matches the current vault snapshot. Restoring also authenticates the contents before installing them. A restore requires an empty vault and does not overwrite an existing one.</p><p>Practise with sample data and check restored contents. Keep the secret for each backup separately: changing today’s credentials does not update older backups. Alvento cannot recreate missing files or recover lost secrets.</p>'),
('Originals and device limits','<p>Imports keep originals by default. Optional original removal verifies eligible local copies first. Supported photos and videos require Android’s confirmation to move to trash; supported documents can be deleted permanently. Cloud and other-app copies can remain, and sync can propagate deletions.</p><p>A compromised phone, keyboard or accessibility service can expose information you type or display. File counts, approximate sizes, thumbnail presence and filesystem times are not hidden. Replacing files with an older copy of the same vault is not detected.</p><p>Release builds block ordinary screenshots; debug builds permit captures for interface review. Deleting files is not guaranteed secure erasure. Readable exports, clipboard history and other copies need separate attention.</p>'),
('What has been checked','<p>The public listing is for NullKey 0.5.3. The release evidence for the earlier 0.4.2 build records 124 JVM tests and a physical Android phone check for the updated icon and back-exit behaviour. These checks are not proof of compatibility with every phone.</p><p>This page describes documented app behaviour; it does not claim that every device was tested.</p><p><a href="'+PRIVACY+'">Read the app privacy policy</a>.</p>')]
page('/security/','Security, recovery & device limits','How NullKey encrypts your files, protects keys and checks backups, with clear limits for optional unlock methods and compromised devices.',article('Your keys.<br>Clear boundaries.','Understand what the current app protects, what it leaves on your device and what recovery depends on.',security)+simple_play_cta())

feature_pages=[
 ('private-photo-vault','A private photo vault for Android','Import private photos into an on-device encrypted vault, keep the original until you have checked the copy, and make a backup you can restore.',[
  ('Bring photos into the vault','Use Android’s document picker to select photo copies for NullKey. Open the unlocked vault and inspect a few images at full size. Originals remain in place by default.'),
  ('Know where protection applies','NullKey encrypts contents stored in its vault. A photo outside the vault, visible while the phone is unlocked, or copied to another app is outside that protection. Hidden and locked folders on Android manufacturers’ devices have their own behaviour.'),
  ('Keep a recoverable copy','Create an encrypted whole-vault backup and wait for its automatic read-back check. Store it separately from the phone and keep its matching passphrase or recovery key somewhere separate. Test restore with sample data into an empty vault.')]),
 ('encrypted-backup','Encrypted backup and restore','Make a verified encrypted copy of a NullKey vault, keep its matching secret separately and practise restoring without risking the original.',[
  ('Create the backup','In NullKey, open the backup action and choose a destination in Android’s document picker. The chosen provider controls where that file is stored and may sync it under its own terms.'),
  ('Check before relying on it','After saving, NullKey automatically rereads the archive, authenticates the index, encrypted item segments and thumbnails, and checks that it matches the vault snapshot. Wait for the message that says the backup was saved and checked; if the check fails, do not rely on that file.'),
  ('Practise a safe restore','Keep the backup and its matching passphrase or recovery key separate. Restore into an empty test vault; restore does not overwrite an existing vault. Check sample contents before treating the process as familiar.'),
  ('Remember older exports','A backup reflects the vault at export time. Later passphrase changes or recovery-key rotation do not update previous backup files. Keep the credential needed for each backup you retain.')])]
for slug,title,description,sections in feature_pages:
 body=article(title,description,[(h,'<p>'+p+'</p>') for h,p in sections],'NullKey / features')
 body+='<section class="section"><h2>Related features</h2><p>'+a('/features/','All NullKey features')+' · '+a('/features/private-photo-vault/','Private photo vault')+' · '+a('/features/encrypted-backup/','Encrypted backup')+'</p><h2>Related guidance</h2><p>'+a('/guides/private-photos-android/','How to keep private photos on Android')+' · '+a('/guides/backup-offline-vault/','How to back up an offline vault')+' · '+a('/guides/recovery-key-vs-backup/','Recovery key or backup?')+'</p>'+play_badge()+'</section>'
 page('/features/'+slug+'/',title,description,body+reviewed_links('features/'+slug)+simple_play_cta())
page('/features/','NullKey features','Explore NullKey’s Android photo vault and encrypted backup workflow.',head('NullKey / features','Private photos.<br>A backup you can check.','See how the current Android app handles private photos and whole-vault encrypted backups.')+art('nk-home')+'<div class="guide-grid section">'+''.join(f'<a class="guide" href="/features/{slug}/"><span class="eyebrow">NullKey feature</span><h2>{title}</h2><p>{description}</p><span class="read">Explore feature</span></a>' for slug,title,description,_ in feature_pages)+'</div>'+reviewed_links('features')+play_badge()+simple_play_cta())

guide_context={
 'store-private-documents-android':{'A sensible routine':' For a photo-specific workflow, see '+a('/guides/private-photos-android/','our guide to private photos on Android')+'; before removing any source copy, follow '+a('/guides/before-deleting-originals/','the copy-check steps')+'. The '+a('/features/private-photo-vault/','NullKey photo vault')+' explains what the app keeps protected.'},
 'hidden-folder-vs-encrypted-vault':{'Where NullKey fits':' For a practical photo routine, read '+a('/guides/private-photos-android/','how to keep private photos on Android')+'; for the account and recovery boundary, see '+a('/guides/vault-without-account/','what “no account” means')+'. Details of the '+a('/features/private-photo-vault/','photo vault feature')+' are here.'},
 'backup-offline-vault':{'Check the backup, then practise restoring':' To understand which secret opens an older export, read '+a('/guides/recovery-key-vs-backup/','recovery key or backup')+'. Before removing source files, follow '+a('/guides/before-deleting-originals/','the copy-check steps')+'. The '+a('/features/encrypted-backup/','encrypted backup feature')+' describes the read-back check.'},
 'before-deleting-originals':{'Give yourself a way back':' A recovery key opens data but does not preserve it; see '+a('/guides/recovery-key-vs-backup/','how the key and backup work together')+'. For private photos, read '+a('/guides/private-photos-android/','the Android photo guide')+' and the '+a('/features/private-photo-vault/','photo vault workflow')+'.'},
 'recovery-key-vs-backup':{'Walk through a sample restore':' For the complete backup routine, follow '+a('/guides/backup-offline-vault/','the offline vault backup guide')+'; to restore onto another phone, see '+a('/guides/restore-nullkey-backup-new-phone/','the new-phone steps')+'. The '+a('/features/encrypted-backup/','encrypted backup feature')+' explains what the app checks.'},
 'vault-without-account':{'You own the recovery plan':' Compare the distinct jobs of a key and a backup in '+a('/guides/recovery-key-vs-backup/','this recovery guide')+'; then follow '+a('/guides/backup-offline-vault/','the backup and restore routine')+'. See the '+a('/features/encrypted-backup/','encrypted backup feature')+' for the file-check details.'},
 'private-photos-android':{'Import and check with sample photos first':' The '+a('/features/private-photo-vault/','private photo vault feature')+' explains what stays protected. Before removing any original, follow '+a('/guides/before-deleting-originals/','the copy-check steps')+'; to compare locked-folder options, read '+a('/guides/hidden-folder-vs-encrypted-vault/','the Android alternatives guide')+'.'},
 'restore-nullkey-backup-new-phone':{'Before changing phones':' Follow '+a('/guides/backup-offline-vault/','the backup creation and read-back steps')+' first, and read '+a('/guides/recovery-key-vs-backup/','which secret belongs to the backup')+'. NullKey’s '+a('/features/encrypted-backup/','encrypted backup workflow')+' is also described here.'}}
for i,(slug,title,description,sections) in enumerate(guides):
    linked_sections=[]
    for h,p in sections:
        suffix=guide_context.get(slug,{}).get(h,'')
        linked_sections.append((esc(h),'<p>'+esc(p)+suffix+'</p>'))
    body=breadcrumb(title)+article(esc(title),esc(description),linked_sections, 'Practical privacy guide', GUIDE_ART.get(slug),guide_cta=True)
    modified=GUIDE_DATES[slug]['modified']
    body+=legacy_extras(slug)+reviewed_links('guides/'+slug)+'<div class="notice">Keep a separate, checked backup of important files. Restore only into an empty vault and check the result before removing an original.</div>'+guide_end_cta()+'<p class="note">'+('Updated '+date_label(modified) if modified!='2026-11-03' else 'Reviewed 3 November 2026')+' · '+a('/guides/','All guides')+'</p>'
    page('/guides/'+slug+'/',title,description,body,guide_schema(slug,title,modified,'2026-11-03'))

for g in new_guides:
    sections=[]
    for sec in g['sections']:
        content=''.join('<p>'+esc(p)+'</p>' for p in sec['p'])
        if sec.get('list'): content+='<ul>'+''.join('<li>'+esc(item)+'</li>' for item in sec['list'])+'</ul>'
        sections.append((esc(sec['h']),content))
    body=breadcrumb(g['title'])+article(esc(g['title']),esc(g['description']),sections,'Practical privacy guide',CLUSTER_ART[g['cluster']],guide_cta=True)
    if g.get('faq'): body+='<section class="section faq"><h2>Frequently asked questions</h2>'+''.join(faq(esc(f['q']),esc(f['a'])) for f in g['faq'])+'</section>'
    body+=sources_block(g['slug'])
    body+='<section class="section"><h2>Related guides</h2><ul>'+''.join('<li>'+a('/guides/'+slug+'/',esc(guide_titles[slug]))+'</li>' for slug in g['related'])+'</ul></section>'
    reviewed=date.fromisoformat(g['reviewed'])
    body+='<div class="notice">Keep a separate, checked backup of important files. Restore only into an empty vault and check the result before removing an original.</div>'+guide_end_cta()+'<p class="note">Reviewed '+f'{reviewed.day} {reviewed:%B %Y}'+' · '+a('/guides/','All guides')+'</p>'
    page('/guides/'+g['slug']+'/',g['title'],g['description'],body,guide_schema(g['slug'],g['title'],g['reviewed']),compact_title=True)

cluster_sections=''
for key,(label,intro) in CLUSTERS.items():
    items=[g for g in guides if LEGACY_CLUSTERS[g[0]]==key]+[(g['slug'],g['title'],g['description'],[]) for g in new_guides if g['cluster']==key]
    if items: cluster_sections+='<section class="section"><h2>'+esc(label)+'</h2><p>'+esc(intro)+'</p><div class="guide-grid">'+guides_cards(items)+'</div></section>'
page('/guides/','Android privacy & backup guides','Practical guides to encrypted vaults, private photos, private documents, recovery keys and offline backups.',head('Practical privacy','A little understanding.<br>A better routine.','Start with the question you have. Keep track of your copies and know how you would recover them.')+hub_cta()+cluster_sections+hub_cta()+(('<p>'+a('/compare/','Compare NullKey with other options')+'</p>') if list((ROOT/'content'/'compare').glob('*.json')) else ''))
about=[('Made by Alvento','<p>NullKey is a product by <a href="https://alvento.uk">Alvento Ltd</a>, a UK company, number 16394298. We build the app around on-device encryption and secrets you hold.</p>'),('Contact and support','<p>Email <a href="mailto:hello@alvento.uk?subject=NullKey%20support">hello@alvento.uk</a> with “NullKey” in the subject. For a problem with the app, tell us the app version, your phone’s system version (Android or iOS) and the steps that led to it.</p><p>Do not send passphrases, recovery keys, backups or private vault contents. Use sample data if you need to describe a problem. For a security issue, use the subject “NullKey security”.</p>'),('App and website privacy','<p>The offline app and this website are separate systems. <a href="'+PRIVACY+'">Read NullKey’s published app privacy policy</a> for the vault, unlock methods, imports, backups and support correspondence.</p><p>This product website includes Google Analytics, which stays off until you accept it in the consent banner. See Alvento’s <a href="https://alvento.uk/privacy/">website privacy notice</a> for details. This applies to the website only: Google Analytics is not part of the NullKey app and does not see your vault or how you use the app, which keeps vault contents on your device. Android has no internet permission; optional purchases and update checks use the platform store services. This product section is hosted with Alvento’s main website. Hosting services may process request and operational information to serve pages. Visiting a website still makes network requests, even though the app itself works offline.</p><p><a href="https://alvento.uk/privacy/">Alvento’s website privacy notice</a> describes the company website and contact services.</p>')]
page('/about/','About NullKey & support','NullKey is made by Alvento Ltd. Find product support, security contact details and the published app privacy policy.',article('A named company.<br>A direct way to reach us.','NullKey is an offline encrypted vault for your phone, made by Alvento Ltd in the UK. It is on Android, iPhone and iPad. Your files stay with you.',about,'About / contact')+simple_play_cta())
TERMS_DATE='10 November 2026'
terms=[
('Who we are','<p>NullKey is an Android app made by Alvento Ltd, a company registered in England and Wales, number 16394298, registered office 124 City Road, London, EC1V 2NX, United Kingdom (“Alvento”, “we”, “us”). Contact us at <a href="mailto:hello@alvento.uk?subject=NullKey">hello@alvento.uk</a>.</p><p>These terms apply to the NullKey app on Google Play (package <code>uk.alvento.nullkeyapp</code>) and to the optional NullKey Unlimited purchase. By installing or using NullKey you agree to them. If you do not agree, do not use the app. Google Play’s own terms also apply to downloading the app and to any purchase.</p>'),
('Who can use NullKey','<p>NullKey is for people aged 18 or over. By installing or using it, you confirm that you are 18 or over. If you are under 18, please do not install or use NullKey.</p>'),
('Why the app works this way','<p>NullKey keeps your notes, documents, files and photos encrypted on your phone, with no account and no developer server. We never receive your vault, its contents or the keys that open it. That means we cannot recover, reset or open your vault for you or for anyone else. Several of the terms below follow from that design.</p>'),
('Your licence','<p>We give you a personal, non-exclusive, non-transferable licence to install and use NullKey on devices you own or control, for lawful personal use or authorised use in your business. You may not sell, rent or redistribute the app, remove its notices, or present a modified version as an official NullKey release. The NullKey name, mark and code remain ours or our licensors’. Third-party components stay under their own licences. Nothing in this section removes rights the law gives you, for example to study software for interoperability.</p>'),
('Lawful use','<p>Privacy and encryption are legitimate purposes. You are responsible for using NullKey lawfully and only for content you have the right to keep. You must not use it to commit or help commit a crime, to keep or share unlawful material, to exploit or abuse another person, to infringe someone else’s privacy or intellectual property, or to hold data you have no right to access.</p><p>Your vault content belongs to you, and so does responsibility for it. We do not host, receive or see it, so we cannot review, remove or hand it over.</p>'),
('Your passphrase, recovery key and backups','<p>You choose your passphrase and receive a recovery key. We do not have either and cannot bypass them. If you lose both, and no other unlock method is still active on your phone, your vault cannot be opened and we cannot help.</p><p>Optional unlock methods you turn on, such as biometrics, your phone’s screen lock or a NullKey pattern, let anyone who can pass them open the vault. Screen-lock and pattern unlock pause after an app update or after seven days without your passphrase, and restoring a backup turns optional unlock methods off, so do not rely on them in place of your passphrase.</p><p>A recovery key opens existing data; it does not replace a backup. Keep your recovery key safe and away from your phone, keep a checked encrypted backup somewhere else, and keep the secret that opens each backup. Do not make NullKey the only copy of anything you cannot replace.</p>'),
('What encryption does and does not protect','<p>NullKey encrypts what it stores on your phone. It does not make you anonymous, it does not protect a phone that is unlocked or compromised, and no security system can defeat every attack. A malicious or compromised phone, keyboard, accessibility service or other app can see what you type or display. The <a href="/security/">security page</a> explains how the app works and its limits.</p>'),
('Removing originals and exporting copies','<p>Importing a file copies it into the vault and keeps the original by default. The optional setting to remove originals deletes eligible source files on this phone only after NullKey checks that the encrypted copy matches. Photos and videos go to Android’s trash after you confirm in Android’s dialog; other supported documents are deleted permanently. Deleting is not a guaranteed secure erase, and cloud, synced or other copies may remain.</p><p>A readable copy you export, and text you copy to the clipboard, are outside NullKey’s protection and may be kept by other apps. Check what you select before you confirm. You are responsible for what you choose to delete or export.</p>'),
('NullKey Unlimited','<p>NullKey is free for up to 30 photos, files and notes. NullKey Unlimited is an optional one-time in-app purchase that removes that limit. It is not a subscription and does not renew. Google Play shows the price for your country before you pay.</p><p>Google Play processes the payment, and Google Play’s terms and refund policy apply to the purchase. The unlock belongs to the Google account that bought it. Buying or restoring it needs Google Play and an internet connection; your vault itself works offline.</p><p>Whether or not you buy, your existing items, editing, export, backup and restore stay free, including a vault that already holds more than 30 items.</p><p>If you buy NullKey Unlimited as a consumer, you have legal rights if it is faulty or not as described, including under the Consumer Rights Act 2015 in the UK. Contact us first so we can help. Nothing in these terms affects those rights.</p>'),
('Requests from authorities','<p>We follow applicable law. We do not hold your vault, its contents or any key to it, so a request cannot make us hand those over. We may hold other information, such as emails you send us and order details Google Play provides to us as the seller. We check requests for authenticity, legal authority and scope, and disclose information we hold only where the law requires or allows it. We may not always be able to tell you about a request, for example where the law forbids it or we cannot identify you.</p>'),
('Our responsibility to you','<p>We supply NullKey with reasonable care and skill. We do not promise that it will be free of errors, work on every device or Android version, or never lose or corrupt data.</p><p>We are responsible for foreseeable loss and damage caused by our breach of these terms or our failure to use reasonable care and skill. We are not responsible for loss that was not foreseeable, or for loss caused by you or by things outside our control, including a lost or forgotten passphrase or recovery key, not keeping a backup, originals you chose to delete, readable copies you exported, or a compromised phone or app.</p><p>Nothing in these terms limits or excludes liability that cannot lawfully be limited or excluded, including for death or personal injury caused by negligence, for fraud or fraudulent misrepresentation, or your statutory rights as a consumer.</p>'),
('Changes and ending','<p>We may update NullKey and these terms. When we change these terms we will update the date on this page, and we will describe a significant change in the app’s release notes or on this page. Older app versions keep the behaviour they were built with.</p><p>You can stop using NullKey at any time by uninstalling it. Uninstalling deletes the vault on your phone, so keep a backup first if you want your data. We cannot remotely access, suspend or erase a vault on your phone. We may stop offering NullKey, or end your licence if you seriously break these terms.</p>'),
('Law and disputes','<p>These terms are governed by the law of England and Wales. If you have a concern, please contact us first. If you are a consumer living in Scotland or Northern Ireland, you can bring a claim in your local courts, and you keep any protection your local law gives you that cannot be waived.</p>'),
('Contact','<p>Alvento Ltd, 124 City Road, London, EC1V 2NX, United Kingdom.<br>Email <a href="mailto:hello@alvento.uk?subject=NullKey">hello@alvento.uk</a> with “NullKey” in the subject. Never send passphrases, recovery keys, backups or private vault contents.</p><p>Read the <a href="'+PRIVACY+'">NullKey privacy policy</a> for how the app handles your information.</p>')]
page('/terms/','NullKey terms of use','The terms for using NullKey and buying NullKey Unlimited, from Alvento Ltd. Your keys, your backups, the one-time purchase and your consumer rights.',article('Terms of use.','The agreement between you and Alvento Ltd for the NullKey app and NullKey Unlimited. Effective '+TERMS_DATE+'.',terms,'NullKey / terms'))

# Directory and listing badges live only on this unlisted page (not in nav or sitemap), Oscar 2026-11-27.
BADGES = ['<a href="https://programmerneeds.com/tools/private-notes-documents-photos-offline-nullkey?utm_source=maker-site&amp;utm_medium=badge&amp;utm_campaign=private-notes-documents-photos-offline-nullkey" target="_blank" rel="noopener"><img src="https://programmerneeds.com/api/badge/private-notes-documents-photos-offline-nullkey?v=10" alt="Find Private notes, documents &amp; photos. Offline. | NullKey on ProgrammerNeeds" width="220" height="54" loading="lazy"></a>',
          '<a href="https://www.producthunt.com/products/nullkey/reviews/new?utm_source=badge-product_review&amp;utm_medium=badge&amp;utm_source=badge-nullkey" target="_blank" rel="noopener noreferrer"><img alt="NullKey - Offline encrypted notes, documents and photos for Android | Product Hunt" width="250" height="54" loading="lazy" src="https://api.producthunt.com/widgets/embed-image/v1/product_review.svg?product_id=1371274&amp;theme=dark"></a>',
          '<a href="https://appbreakup.com/apps/nullkey?ref=badge" target="_blank" rel="noopener"><img src="/appbreakup-badge.svg" alt="NullKey on AppBreakup" width="178" height="54" loading="lazy"></a>']
page('/featured/','Where NullKey is listed','Directories and app listings where NullKey is featured: the offline encrypted vault for private notes, documents and photos on Android.','<div class="page-head"><h1>Where NullKey is listed</h1><p class="lead">Directories and app listings that feature NullKey.</p></div><section class="section"><div class="badge-list">'+''.join(BADGES)+'</div></section>')
# Comparison pages are generated only from supplied, validated content.
from compare_pages import load as load_comparisons, render as render_comparisons
render_comparisons(globals(), load_comparisons())
# Install only generated product files; the existing app privacy page is preserved.
for source in OUT.rglob('*'):
    if source.is_file():
        target = ROOT.parents[1] / 'nullkey' / source.relative_to(OUT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
print(f'Built {len(routes)} integrated NullKey pages; existing privacy policy preserved', flush=True)
# Publication gate: report all existing and new violations, and fail the build.
raise SystemExit(subprocess.call([sys.executable, str(ROOT/'check.py')]))
