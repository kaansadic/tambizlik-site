"""Yasal metinleri (cift-uygulamasi/yasal/*.md) site sayfalarına dönüştürür. Çalıştır: python build.py"""
import html, os, re

KOK = os.path.dirname(os.path.abspath(__file__))
KAYNAK = os.path.join(KOK, '..', 'cift-uygulamasi', 'yasal')
SAYFALAR = {
    'gizlilik-politikasi.md': ('gizlilik', 'Gizlilik Politikası'),
    'kvkk-aydinlatma-metni.md': ('kvkk', 'KVKK Aydınlatma Metni'),
    'kullanim-kosullari.md': ('kosullar', 'Kullanım Koşulları'),
}
LINKLER = {md: f'/{klasor}/' for md, (klasor, _) in SAYFALAR.items()}


def satir_ici(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'`(.+?)`', r'<code>\1</code>', t)

    def link(m):
        hedef = LINKLER.get(os.path.basename(m.group(2)), m.group(2))
        return f'<a href="{hedef}">{m.group(1)}</a>'

    return re.sub(r'\[([^\]]+)\]\(([^)]+)\)', link, t)


def hucreler(satir):
    return [c.strip() for c in satir.strip().strip('|').split('|')]


def donustur(md):
    out, liste, tablo, alinti = [], None, [], []

    def kapat():
        nonlocal liste, tablo, alinti
        if liste:
            out.append(f'</{liste}>')
            liste = None
        if tablo:
            satirlar = [r for r in tablo if not re.match(r'^\|[\s:|-]+\|$', r)]
            out.append('<table><thead><tr>' + ''.join(f'<th>{satir_ici(c)}</th>' for c in hucreler(satirlar[0])) + '</tr></thead><tbody>')
            out.extend('<tr>' + ''.join(f'<td>{satir_ici(c)}</td>' for c in hucreler(r)) + '</tr>' for r in satirlar[1:])
            out.append('</tbody></table>')
            tablo = []
        if alinti:
            out.append('<blockquote>' + ''.join(f'<p>{satir_ici(a)}</p>' for a in alinti) + '</blockquote>')
            alinti = []

    for s in md.split('\n'):
        if s.startswith('|'):
            if not tablo:
                kapat()
            tablo.append(s.strip())
            continue
        if s.startswith('>'):
            if not alinti:
                kapat()
            alinti.append(s.lstrip('>').strip())
            continue
        m_ul = re.match(r'^\s*[-*] (.*)', s)
        m_ol = re.match(r'^\s*\d+\. (.*)', s)
        if m_ul or m_ol:
            tur = 'ul' if m_ul else 'ol'
            if liste != tur:
                kapat()
                out.append(f'<{tur}>')
                liste = tur
            out.append(f'<li>{satir_ici((m_ul or m_ol).group(1))}</li>')
            continue
        kapat()
        m = re.match(r'^(#{1,3}) (.*)', s)
        if m:
            n = len(m.group(1))
            out.append(f'<h{n}>{satir_ici(m.group(2))}</h{n}>')
        elif s.strip():
            out.append(f'<p>{satir_ici(s)}</p>')
    kapat()
    return '\n'.join(out)


sablon = open(os.path.join(KOK, 'yasal-sablon.html'), encoding='utf-8').read()
eksik = []
for md, (klasor, baslik) in SAYFALAR.items():
    metin = open(os.path.join(KAYNAK, md), encoding='utf-8').read()
    # [AVUKAT: ...] notları yalnızca kaynak metinde kalır, sitede gösterilmez
    metin = re.sub(r' ?\[AVUKAT[^\]]*\]', '', metin)
    bos = sorted(set(re.findall(r'\[(?:ADRES|TARİH|İLETİŞİM E-POSTASI|X|DOĞRULA)\]', metin)))
    if bos:
        eksik.append(f'{md}: {", ".join(bos)}')
    os.makedirs(os.path.join(KOK, klasor), exist_ok=True)
    sayfa = sablon.replace('{{BASLIK}}', baslik).replace('{{ICERIK}}', donustur(metin))
    with open(os.path.join(KOK, klasor, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(sayfa)
    print('yazıldı:', f'{klasor}/index.html')
if eksik:
    print('\nDİKKAT, doldurulmamış alanlar var:\n  ' + '\n  '.join(eksik))
