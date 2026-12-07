#!/usr/bin/env python3
"""Crea un EPUB 3 dai quattro articoli Astro pubblicati su Sándor Ferenczi.
Richiede solo la libreria standard di Python.
"""
from __future__ import annotations

import html
import re
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "downloads" / "ferenczi-diario-clinico-gennaio-1932.epub"
FILES = [
    ("7-gennaio-1932-insensibilita-analista", "7 gennaio 1932",
     "L'insensibilità dell'analista e il valore dell'autenticità nella cura"),
    ("10-gennaio-1932-pensare-con-il-corpo", "10 gennaio 1932",
     "Pensare con il corpo: trauma, isteria e linguaggio degli organi"),
    ("17-gennaio-1932-analisi-reciproca", "17 gennaio 1932",
     "L'analisi reciproca: autenticità, limiti e responsabilità dell'analista"),
    ("26-gennaio-1932-noia-conflitto-psichico", "26 gennaio 1932",
     "La noia come conflitto psichico: desiderio, aggressività e inibizione"),
]

class XHTMLCleaner(HTMLParser):
    allowed = {"h2", "h3", "p", "strong", "em", "i", "b", "ul", "ol", "li", "blockquote", "a", "br"}
    voids = {"br"}
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.chunks = []
        self.stack = []
    def handle_starttag(self, tag, attrs):
        if tag in self.allowed:
            if tag == "a":
                target = dict(attrs).get("href", "")
                if target.startswith("/"):
                    target = "https://dottclemente.it" + target
                self.chunks.append('<a href="' + html.escape(target, quote=True) + '">')
            elif tag in self.voids:
                self.chunks.append("<br />")
            else:
                self.chunks.append("<" + tag + ">")
            if tag not in self.voids:
                self.stack.append(tag)
    def handle_endtag(self, tag):
        if tag in self.allowed and tag not in self.voids and tag in self.stack:
            while self.stack:
                closing = self.stack.pop()
                self.chunks.append("</" + closing + ">")
                if closing == tag:
                    break
    def handle_data(self, data):
        self.chunks.append(html.escape(data, quote=False))
    def output(self):
        while self.stack:
            self.chunks.append("</" + self.stack.pop() + ">")
        return "".join(self.chunks)

def clean(fragment):
    c = XHTMLCleaner()
    c.feed(fragment)
    result = c.output()
    ET.fromstring('<root xmlns="http://www.w3.org/1999/xhtml">' + result + '</root>')
    return result

def xhtml(title, body):
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" lang="it" xml:lang="it">'
            '<head><meta charset="utf-8"/><title>' + html.escape(title) +
            '</title><link rel="stylesheet" type="text/css" href="style.css"/></head>'
            '<body>' + body + '</body></html>')

def read_article(slug, date, title):
    path = ROOT / "src" / "pages" / "sandor-ferenczi" / (slug + ".astro")
    source = path.read_text(encoding="utf-8")
    match = re.search(r'<article class="article-shell">(.*?)</article>', source, re.S)
    if not match:
        raise ValueError(f"Corpo articolo non trovato: {path}")
    fragment = match.group(1)
    # I rinvii al sito in coda sono navigazione web, non testo editoriale.
    fragment = re.sub(r'<p>\s*<a href="/sandor-ferenczi/[^"]+">(?:Leggi l.articolo precedente:|Torna alla sezione).*?</a>\s*</p>', '', fragment, flags=re.S)
    # Rimuovi eventuali link di navigazione finali.
    fragment = re.sub(r'<p>\s*<a href="/sandor-ferenczi/">Torna alla sezione Sándor Ferenczi</a>\.?\s*</p>', '', fragment)
    main = clean(fragment)
    intro_match = re.search(r'<p class="lead">(.*?)</p>', source, re.S)
    intro = '<p class="lead">' + clean(intro_match.group(1)) + '</p>' if intro_match else ''
    body = ('<section class="chapter"><p class="eyebrow">Dal Diario clinico · ' +
            html.escape(date) + '</p><h1>' + html.escape(title) +
            '</h1>' + intro + '<article>' + main + '</article></section>')
    return xhtml(title, body)

STYLE = """
@charset "utf-8";
body { font-family: Georgia, "Times New Roman", serif; line-height: 1.65;
       color:#223148; background:#fffdf9; margin:0 6%; }
h1,h2,h3 { font-family: Georgia,serif; font-weight:normal; line-height:1.22;
           color:#18324b; page-break-after:avoid; }
h1 { font-size:2em; margin:0.4em 0 0.8em; }
h2 { font-size:1.34em; margin:1.8em 0 0.5em; border-bottom:1px solid #d5dadf; padding-bottom:.25em; }
h3 { font-size:1.13em; }
p { margin:.6em 0 1em; orphans:2; widows:2; }
a { color:#236a73; }
strong { font-weight:bold; }
.lead { font-size:1.14em; color:#4b6170; margin-bottom:2em; }
.eyebrow { font-family:sans-serif; text-transform:uppercase; font-size:.75em;
  letter-spacing:.12em; color:#527a82; margin-top:1.5em; }
.cover { text-align:center; padding-top:19%; }
.cover .small { font: .9em sans-serif; text-transform:uppercase; letter-spacing:.18em; color:#5f797d; }
.cover h1 { font-size:2.6em; margin:1em .1em .25em; }
.cover .sub { font-size:1.3em; color:#536b74; }
.cover .author { margin-top:4em; font-size:1.2em; }
.toc li { margin:.7em 0; }
.chapter { page-break-before:always; }
ul { padding-left:1.4em; }
"""
COVER_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1500" viewBox="0 0 1000 1500">
<rect width="1000" height="1500" fill="#132f43"/>
<rect x="76" y="77" width="848" height="1346" fill="none" stroke="#d7bb88" stroke-width="2"/>
<path d="M170 300 H830" stroke="#d7bb88" stroke-width="3"/>
<text x="500" y="390" font-family="Georgia,serif" font-size="55" fill="#e7d4a9" text-anchor="middle">SÁNDOR FERENCZI</text>
<text x="500" y="610" font-family="Georgia,serif" font-size="94" fill="#ffffff" text-anchor="middle">DIARIO</text>
<text x="500" y="710" font-family="Georgia,serif" font-size="94" fill="#ffffff" text-anchor="middle">CLINICO</text>
<text x="500" y="810" font-family="Georgia,serif" font-size="62" fill="#e7d4a9" text-anchor="middle">Gennaio 1932</text>
<path d="M170 940 H830" stroke="#d7bb88" stroke-width="3"/>
<text x="500" y="1030" font-family="Georgia,serif" font-size="38" fill="#e6e9e9" text-anchor="middle">Quattro letture commentate</text>
<text x="500" y="1210" font-family="Georgia,serif" font-size="42" fill="#ffffff" text-anchor="middle">Dott. Gianni Clemente</text>
<text x="500" y="1280" font-family="Georgia,serif" font-size="25" fill="#d0d6db" text-anchor="middle">dottclemente.it</text>
</svg>"""
CONTAINER = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""

def make_epub():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    titles = [f"{date} — {title}" for _, date, title in FILES]
    toc_items = ''.join(f'<li><a href="chapter{i}.xhtml">{html.escape(title)}</a></li>' for i, title in enumerate(titles, 1))
    navigation = xhtml("Indice", '<nav epub:type="toc" xmlns:epub="http://www.idpf.org/2007/ops" id="toc"><h1>Indice</h1><ol class="toc">' + toc_items + '</ol></nav>')
    cover = xhtml("Copertina", '<section class="cover"><p class="small">Quaderni di psicoanalisi</p><h1>Sándor Ferenczi</h1><p class="sub">Diario clinico · Gennaio 1932</p><p>Quattro letture commentate: 7, 10, 17 e 26 gennaio</p><p class="author">Dott. Gianni Clemente</p><p>dottclemente.it</p></section>')
    preface = xhtml("Nota introduttiva", '<section><h1>Nota introduttiva</h1><p>Questa raccolta riunisce in ordine cronologico i quattro articoli dedicati al <em>Diario clinico</em> di Sándor Ferenczi pubblicati su dottclemente.it. I testi vengono ripresi dalle versioni del sito, senza riassumerli: sono stati adattati soltanto la navigazione e l’impaginazione per la lettura in formato EPUB.</p><p>I contributi propongono una lettura storico-clinica delle annotazioni di Ferenczi e distinguono le sue ipotesi teoriche dalle conoscenze mediche contemporanee. Le parole attribuite all’autore sono parafrasi quando non diversamente indicato.</p><p><strong>Fonte principale:</strong> S. Ferenczi, <em>The Clinical Diary of Sándor Ferenczi</em>, a cura di Judith Dupont, Harvard University Press, 1988, traduzione inglese di Michael Balint e Nicola Zarday Jackson.</p></section>')
    manifest = [
        '<item id="css" href="style.css" media-type="text/css"/>',
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>',
        '<item id="cover-image" href="cover.svg" media-type="image/svg+xml" properties="cover-image"/>',
        '<item id="preface" href="preface.xhtml" media-type="application/xhtml+xml"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
    ]
    spine = ['<itemref idref="cover"/>', '<itemref idref="preface"/>']
    chapters = {}
    for i, (slug, date, title) in enumerate(FILES, 1):
        content = read_article(slug, date, title)
        ET.fromstring(content.replace('<!DOCTYPE html>', ''))
        chapters[f"OEBPS/chapter{i}.xhtml"] = content
        manifest.append(f'<item id="c{i}" href="chapter{i}.xhtml" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="c{i}"/>')
    navmap = ''.join('<navPoint id="navPoint%s" playOrder="%s"><navLabel><text>%s</text></navLabel><content src="chapter%s.xhtml"/></navPoint>' % (i, i, html.escape(label), i) for i, label in enumerate(titles, 1))
    ncx = ('<?xml version="1.0" encoding="utf-8"?>'
           '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
           '<head><meta name="dtb:uid" content="ferenczi-diario-clinico-2026"/></head>'
           '<docTitle><text>Sándor Ferenczi: Diario clinico, gennaio 1932</text></docTitle>'
           '<navMap>' + navmap + '</navMap></ncx>')
    opf = ('<?xml version="1.0" encoding="utf-8"?>'
           '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pub-id" xml:lang="it">'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/">'
           '<dc:identifier id="pub-id">urn:uuid:ad56c6a9-9ce0-4b9b-a67f-37722b9232fb</dc:identifier>'
           '<dc:title>Sándor Ferenczi: letture del Diario clinico, gennaio 1932</dc:title>'
           '<dc:creator>Dott. Gianni Clemente</dc:creator>'
           '<dc:language>it</dc:language>'
           '<dc:publisher>dottclemente.it</dc:publisher>'
           '<dc:description>Quattro letture commentate del Diario clinico del 7, 10, 17 e 26 gennaio 1932.</dc:description>'
           '<meta property="dcterms:modified">' + datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + '</meta>'
           '</metadata><manifest>' + ''.join(manifest) + '</manifest>'
           '<spine toc="ncx">' + ''.join(spine) + '</spine></package>')
    with zipfile.ZipFile(OUT, "w") as z:
        z.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        items = {
            "META-INF/container.xml": CONTAINER,
            "OEBPS/content.opf": opf,
            "OEBPS/nav.xhtml": navigation,
            "OEBPS/toc.ncx": ncx,
            "OEBPS/cover.xhtml": cover,
            "OEBPS/cover.svg": COVER_SVG,
            "OEBPS/preface.xhtml": preface,
            "OEBPS/style.css": STYLE
        }
        items.update(chapters)
        for name, value in items.items():
            z.writestr(name, value.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
    print(f"EPUB creato: {OUT} ({OUT.stat().st_size} bytes)")
if __name__ == "__main__":
    make_epub()
