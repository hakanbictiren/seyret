#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vavoo JSON -> playlist.m3u

Kurallar:
  1. Adı (1) ile biten bir kanal, aynı grupta (7) ya da (6) ile biten karşılığı varsa kopya sayılıp silinir;
     karşılığı yoksa (benzersizse) korunur. (7) ve (6) ile bitenlerin hepsi aynen kalır.
  2. Diğer ülke grupları JSON'daki sırasıyla aynen kalır.
  3. Turkey kanalları kategori alt gruplarına bölünür ("Turkey - Ulusal", "Turkey - Haber", ...)
     ve Turkey bloğu, ilk Turkey kanalının bulunduğu yere konur.
  4. Her alt grupta önce Digiturk numara sırası, ardından Exxen, D-Smart, Kablo TV, TV+, Tivibu
     ve hiçbir listede olmayanlar (alfabetik) gelir.

Kullanım:
  python convert.py                      # adresten indirir, playlist.m3u yazar
  python convert.py --input index.json   # yerel JSON dosyasından
"""
import argparse, collections, json, re, sys, time, urllib.request

URL = 'https://www.vavoo.to/live2/index?output=json'
OUT = 'playlist.m3u'
MIN_CHANNELS = 1000      # bundan az kanal geliyorsa dosya ezilmez (bozuk indirme koruması)

DATA = r"""
0|1|BEIN HD;BEIN
0|2|BEIN MOVIES PREMIERE
0|3|BEIN MOVIES PREMIERE 2
0|4|BEIN MOVIES TURK
0|5|BEIN MOVIES STARS
0|6|BEIN SERIES 1
0|7|BEIN SERIES 2
0|7.1|BEIN MOVIES ACTION
0|7.2|BEIN MOVIES ACTION 2
0|7.3|BEIN SERIES 3
0|7.4|BEIN SERIES 4
0|7.5|BEIN SERIES COMEDY
0|7.6|BEIN SERIES DRAMA
0|7.7|BEIN SERIES SCI-FI
0|7.8|BEIN SERIES VICE
0|18|BEIN IZ;BEIN IZ TV
0|19|BEIN HOME ENTERTAINMENT
0|21|BEIN GURME
0|22|SHOW TV;SHOW
0|23|TRT 1
0|24|KANAL D
0|25|ATV
0|26|NOW TV;NOW;FOX;FOX TV
0|27|STAR TV;STAR
0|28|TV8;TV 8
0|28.5|TV8 INT;TV 8 INTERNATIONAL;TV8 INTERNATIONAL
0|29|360;KANAL 360
0|29.5|360 PLUS
0|30|CNBC-E;CNBCE
0|31|BLOOMBERG HT;BLOOMBERGHT
0|32|A HABER
0|33|TRT HABER
0|34|KANAL 7
0|35|A2 TV;A2
0|36|BEYAZ TV;BEYAZ
0|37|TV100;TV 100
0|38|ULKE TV
0|39|TVNET;TV NET
0|40|KANAL 24
0|41|NTV;NTV HABER
0|42|CNN TURK
0|43|A PARA
0|44|HABERTURK;HABER TURK
0|45|TGRT HABER
0|46|EKOTURK;EKO TURK
0|47|HABER GLOBAL;GLOBAL HABER
0|48|TELE1;TELE 1
0|49|EKOL TV
0|50|FLASH HABER;FLASH HABER TV;FLASH TV
0|51|LIDER HABER
0|52|ULUSAL TV;ULUSAL KANAL
0|53|HALK TV
0|54|TEVE2;TEVE 2;TV2
0|55|TV8.5;TV8 5;TV 8.5;TV85
0|56|TRT 3
0|57|TRT AVAZ
0|58|TRT KURDI
0|59|TURKHABER TV;TURK HABER TV
0|60|SOZCU TV;SOZCU;SZC;SOZCU SZC TV
0|61|TRT TURK
0|62|KRT;KRT TV
0|63|BENGUTURK;BENGU TURK
0|64|EKOL SPORTS;EKOL SPOR
0|65|TV4;TV 4
0|66|TRT 2
0|67|VAV TV
0|68|DIYANET TV;TRT DIYANET
0|68.5|TRT DIYANET COCUK
0|69|AKIT TV
0|70|GZT
0|71|BI KANAL
0|72|MK TV
0|73|TYT TURK
0|75|HT SPOR
0|76|FB TV
0|77|BEIN SPORTS 1;BEIN 1;BEIN SPOTS1;BEIN SPORTS 1 50 FPS;BEIN SPORTS 1 PLUS
0|78|BEIN SPORTS 2
0|79|BEIN SPORTS 3
0|80|BEIN SPORTS 4
0|81|BEIN SPORTS 5
0|82|BEIN SPORTS MAX 1
0|83|BEIN SPORTS MAX 2
0|85|BEIN SPORTS HABER
0|86|TRT SPOR
0|87|TRT SPOR YILDIZ
0|88|A SPOR
0|89|TJK TV
0|90|SPORTS TV
0|91|EUROSPORT 1;EUROSPORT1
0|92|EUROSPORT 2;EUROSPORT2
0|99|TLC;TLC TV
0|101|MCM TOP
0|102|MEZZO
0|104|TRT MUZIK
0|105|TMB TV;TMB
0|110|FASHION TV
0|114|BBC FIRST
0|130|RAI UNO
0|131|TV5 MONDE
0|133|TRT ARABI
0|134|CGTN
0|138|EURONEWS
0|139|BLOOMBERG
0|140|A NEWS
0|141|BBC WORLD NEWS
0|142|TRT WORLD
0|143|CNN INTERNATIONAL
0|144|AL JAZEERA ENGLISH
0|145|AL JAZEERA
0|146|FRANCE 24
0|147|AL QURAN AL KAREEM
0|148|AL SUNNAH AL NABAWIYAH
0|149|NHK WORLD
0|152|TRT EBA TV;TRT EBA
0|152.1|TRT EBA ILKOKUL;EBA TV ILKOKUL;TRT EBA TV ILKOKUL
0|152.2|TRT EBA ORTAOKUL;EBA TV ORTAOKUL;TRT EBA TV ORTAOKUL
0|152.3|EBA TV LISE;TRT EBA LISE;TRT EBA TV LISE
0|160|TRT COCUK
0|161|CBEEBIES
0|162|BABY TV
0|164|DA VINCI;DA VINCI LEARNING;DA VINCI KIDS
0|165|DISNEY JUNIOR;DISNEY JR
0|166|STOON TV
0|169|CARTOON NETWORK
0|170|MINIKA GO;MINICA GO
0|171|NICK JR;NICK JUNIOR
0|173|NICKELODEON
0|174|MINIKA COCUK
0|181|NATIONAL GEOGRAPHIC;NAT GEO
0|183|BBC EARTH
0|183.5|BBC EARTH PREMIERE
0|184|TARIH TV
0|185|NAT GEO WILD;NATIONAL GEOGRAPHIC WILD
0|186|DMAX
0|189|YABAN TV;YABAN
0|190|TRT BELGESEL
0|191|DISCOVERY CHANNEL
0|193|TGRT BELGESEL
0|194|CGTN DOCUMENTARY
0|201|BEIN BOX OFFICE 1
0|201.1|BEIN BOX OFFICE 2
0|201.2|BEIN BOX OFFICE 3
0|204|TARAFTAR
0|205|TARAFTAR 2
0|206|TARAFTAR 3
0|224|EURO D;KANAL AVRUPA
0|227|EURO STAR;EUROSTAR
0|228|TGRT EU
0|230|SHOW TURK;SHOW TURK EUROPA
0|231|ATV AVRUPA;ATV EUROPA
0|231.5|KANAL 7 AVRUPA;KANAL 7 EUROPA
0|401|ALEM FM;ALEM RADYO
0|409|BEST FM;BEST FM TURKE POP
0|411|KRAL POP RADYO;KRAL POP;KRAL POP RADYO TURKE POP
0|414|SHOW RADYO;SHOW RADYO TURKE POP
0|415|KRAL FM;KRAL FM ARABESK
0|419|NUMBER ONE TURK FM
0|430|POWER FM
0|431|NR1 FM
0|432|MASAL RADYO
0|600|SHOWMAX
0|601|LUYS TV
0|602|KANAL B
0|603|KOY TV
0|604|KANAL 58
0|605|SEMERKAND TV;SEMERKAND
0|606|KANAL 12
0|607|KANAL V;ANTALYA KANAL V
0|608|TEMPO TV;TEMPO
0|609|KANAL 15
0|610|TIVI 6
0|611|CIFTCI TV
0|612|KANAL 23
0|613|SUN RTV
0|614|KOZA TV
0|615|D ANADOLU;ANADOLU DERNEK TV;ANADOLU DERNEK
0|616|KON TV;KONYA KON TV
0|617|MELTEM TV;MELTEM
0|618|GUNEYDOGU TV;GUNEYDOGU
0|619|TV 41
0|620|GONCA TV
0|621|AS TV;AS TV BURSA
0|622|KANAL FIRAT
0|623|TV DEN
0|624|ORDU ALTAS TV;ALTAS TV ORDU;ALTAS TV
0|625|ER TV;ERTV
0|626|TEK RUMELI TV
0|627|CAY TV
0|629|KANAL 33
0|630|RUMELI TV
0|631|KANAL 3
0|632|KADIRGA TV;KADIRGA
0|633|BIR TV
0|634|AKSU TV
0|635|AGRO TV
0|636|TV 52;TV 52 ORDU
0|637|GRT
0|638|KANAL 26;ESKISEHIR KANAL 26
0|639|EKINTURK TV;EKIN TURK
0|641|NEO HABER
0|642|TV 42
0|643|ES TV
0|645|TV KAYSERI
0|648|K KARDELEN TV;KARDELEN TV
0|649|TV 1
0|652|YILDIZ EN;YILDIZ EN TV;YILDIZ TV EN
0|653|MERCAN TV
0|654|LINE TV
0|657|A VUSLAT TV;VUSLAT TV
0|658|GOZDE TV
0|660|ZAROK TV
0|661|EDESSA TV
0|662|KANAL URFA
0|663|EGE TV;EGE TURK TV
0|664|HRT TV;HRT
0|665|GRT TV
0|678|BRTV B KARADENIZ;BRTV;KARADENIZ BRTV
0|679|BRT 1
0|680|BRT 2
0|681|BRT 3
0|682|ADA TV
0|683|KIBRIS GENC TV
0|684|TV 2020
0|685|KANAL T;KIBRIS KANAL T
0|686|KIBRIS TV
2|3|SINEMA TV
2|4|SINEMA TV 2
2|5|SINEMA TV AKSIYON;SINEMA AKSIYON TV;SINEMA AKSIYON 1
2|6|SINEMA TV AKSIYON 2;SINEMA AKSIYON 2
2|7|SINEMA TV AILE;SINEMA AILE TV;SINEMA AILE 1
2|8|SINEMA TV AILE 2;SINEMA AILE 2
2|9|SINEMA TV KOMEDI;SINEMA KOMEDI TV;SINEMA KOMEDI
2|10|SINEMA TV KOMEDI 2;SINEMA KOMEDI 2
2|10.5|SINEMA YERLI 1;SINEMA TV YERLI;SINEMA YERLI
2|10.6|SINEMA YERLI 2;SINEMA TV YERLI 2
2|11|SINEMA 1001;SINEMA 1001 TV;SINEMA TV 1001
2|12|SINEMA 1002;SINEMA 1002 TV;SINEMA TV 1002
2|13|FILMBOX
2|14|MOVIESMART CLASSIC;MOVIE SMART CLASSIC
2|15|MOVIESMART TURK;MOVIE SMART TURK
2|1|MOVIESMART PREMIUM;MOVIE SMART PREMIUM
2|2|MOVIESMART PREMIUM 2;MOVIE SMART PREMIUM 2
2|6.5|MOVIESMART ACTION;MOVIE SMART ACTION
2|7.5|MOVIESMART FEST
2|16|DIZISMART PREMIUM;DIZI SMART PREMIUM
2|18|FX
2|19|FOX CRIME
2|20|DIZISMART MAX;DIZI SMART MAX
2|34|24;24 TV;24 HABER
2|36|SHOW MAX 
2|39|UCANKUS TV;UCANKUS
2|46.5|24 KITCHEN
2|57|HISTORY;HISTORY CHANNEL
2|58|DOCUBOX
2|61|DISCOVERY SCIENCE
2|62|INVESTIGATION DISCOVERY;DISCOVERY ID
2|71|FAST FUNBOX
2|72|NBA TV
2|74|TAY TV;T A Y TV;TAY
2|77|SMART SPOR;SPOR SMART;SMART SPOR 1;SPOR SMART 1
2|81|FIGHT BOX
2|82|SPOR SMART 2;SMART SPOR 2
2|87|KANAL 4
2|102|TV5
2|103|TRT 3 SPOR
2|107|LIDER TV
2|112|DREAM TURK
2|111|DREAM TV
2|113|TMB DOGU
2|114|NUMBER1 TV;NUMBER 1;NR1;NUMBER1
2|115|NUMBER ONE TURK;NUMBER1 TURK;NR1 TURK;NUMBER 1 TURK
2|116|TURKCE POP
2|117|TURKISH SILK
2|119|POWER TV;POWER
2|121|SMART COCUK;COCUK SMART
2|122|BOOMERANG
2|130|SPACETOON
2|144|VIZYON TURK
2|153|LINE TV
2|205|YILDIZ EN TV
2|286|TRT 4K;TRT4K
2|287|SAUDI QURAN TV
2|296|ROSSIA 24
3|2|SINEMA TV HD
3|116|ANIMAL PLANET
3|114|VIASAT NATURE
3|119|VIASAT HISTORY
3|120|TREK
3|130|VIASAT EXPLORE
3|131|ANIMAUX
3|134|CHASSE PECHE;CHASSE ET PECHE
3|229|AUTOMOTO
3|240|S SPORT
3|241|S SPORT 2
3|243|EDGE SPORT
3|244|TRT SPOR 2
3|333|FOXLIFE
3|455.5|DISNEY CHANNEL
3|459|DUCK TV
3|460|ENGLISH CLUB TV
3|66|BRT 1 HD
4|2|EPIC DRAMA
4|96|LOVE NATURE;LOVE AND NATURE
4|105|GAMETOON
4|103|FASHION TV UHD
4|140.5|KRAL POP
4|172|MYZEN TV
5|1|TIVIBU
5|56|24 KITCHEN
5|125|NICKTOONS
5|143|BBC FIRST
0|634.1|AKSU TV K MARAS;KAHRAMANMARAS AKSU TV
0|622.1|ELAZIG KANAL FIRAT
0|662.1|ANLIURFA KANAL URFA
0|612.1|ELAZIG KANAL 23
0|653.1|ADIYAMAN MERCAN TV
0|665.1|GAZIANTEP GRT TV
2|148|ILKE TV
2|204|KANAL 42;KANAL 42 KONYA
2|210|BURSA TV
2|214|ON 4;ON4 TV;ON 4 TV
2|242|CEM TV
2|245|BEYKENT TV
2|255|MAVI KARADENIZ;MAVI KARADENIZ TV
2|257|VATAN TV
2|264|TV 264
2|265|UZAY TV
2|270|KANAL 28
2|280|KOCAELI TV;YENI KOCAELI TV
4|132|NR1 TV
4|133|POWER TV
4|133.5|POWER DANCE;POWER LOVE
4|136|NR1 TURK
4|137|POWER TURK;POWER TURK TV
4|137.5|POWERTURK AKUSTIK;POWERTURK SLOW;POWERTURK TAPTAZE
4|141|NR1 ASK;NUMBER 1 ASK
4|142|NR1 DAMAR;NUMBER 1 DAMAR
4|143|NR1 DANCE;NUMBER 1 DANCE
"""

TR = str.maketrans({'İ':'I','ı':'I','Ş':'S','ş':'S','Ğ':'G','ğ':'G','Ü':'U','ü':'U','Ö':'O','ö':'O','Ç':'C','ç':'C',
                    'Â':'A','â':'A','Î':'I','î':'I','Û':'U','û':'U','ʜ':'H','ᴅ':'D'})
BROKEN = [
 (r'\bT RKIYEM\b','TURKIYEM'),(r'\bT RK E\b','TURKE'),(r'\bT RK\b','TURK'),(r'\bS NEMA\b','SINEMA'),
 (r'\bM N KA\b','MINIKA'),(r'\bOCUK\b','COCUK'),(r'\bLKE\b','ULKE'),(r'\bS ZC\b','SOZCU'),
 (r'\bAKS YON\b','AKSIYON'),(r'\bB L MKURGU\b','BILIMKURGU'),(r'\bV ZYON\b','VIZYON'),
 (r'\bKOMED\b','KOMEDI'),(r'\bYERL\b','YERLI'),(r'\bA LE\b','AILE'),(r'\bAK T\b','AKIT'),
 (r'\bKURD\b','KURDI'),(r'\bVINC\b','VINCI'),(r'\bM Z K\b','MUZIK'),(r'\bESK EH R\b','ESKISEHIR'),
 (r'HABERT RK','HABERTURK'),(r'\bBENG\b','BENGU'),(r'\bBENGU TURK\b','BENGUTURK'),
]
QUAL = {'HD','FHD','UHD','SD','HEVC','RAW','H265','H264','4K','8K','FPS'}
def clean(name):
    n=name.strip()
    n=re.sub(r'\s*\(\d+\)\s*$','',n)           # trailing (n)
    n=n.translate(TR).upper()
    q4k=False
    if n.startswith('4K TR:'):
        q4k=True; n=n[6:].strip()
    n=re.sub(r'\[[^\]]*\]','',n)               # [LIVE DURING EVENTS ONLY]
    n=re.sub(r'\([^)]*\)','',n)                # (720P) (TURKEY) (FR) ...
    for a,b in BROKEN: n=re.sub(a,b,n)
    n=n.replace('+',' PLUS ') if re.search(r'PLUS|\+\d|SPORT\+',n) else n.replace('+',' ')
    feed = 'FEED' in n
    n=n.replace(',', '.')
    toks=re.findall(r'[A-Z0-9]+(?:\.[0-9]+)?|[A-Z0-9]+',n)
    return toks,q4k,feed
def tokens_to_keys(toks):
    if toks==['TRT','4K']: return 'TRT4K'
    base=[t for t in toks if t not in QUAL and t!='FEED']
    k=''.join(base).replace('.','')
    return k

def qrank(raw,toks,q4k):
    u=raw.upper()
    s=set(toks)
    if re.search(r'H265|HEVC',u): return 5
    if 'UHD' in s or ('4K' in s and not q4k): return 0
    if 'FHD' in s: return 1
    if 'HD' in s: return 2
    if q4k: return 4
    if 'H265' in s or 'HEVC' in s: return 5
    if 'SD' in s: return 6
    if 'RAW' in s: return 7
    return 3

# build alias table
alias={}
for line in DATA.strip().split('\n'):
    if not line.strip(): continue
    t,num,names=line.split('|')
    t=int(t); num=float(num)
    for nm in names.split(';'):
        toks,_,_=clean(nm.strip())
        k=tokens_to_keys(toks)
        if not k: continue
        if k not in alias or t<alias[k][0]:
            alias[k]=(t,num)
        # keep lowest tier; same tier keep lowest number already first

def special(raw,toks,key):
    """rule-based matches. returns (tier,num) or None"""
    u=' '.join(toks)
    m=re.match(r'^EXXEN(?: TV)?(?: SPORT?S?| SPOR)?\s*(\d+)?',u)
    if raw.upper().startswith('EXXEN') or ' EXXEN' in raw.upper():
        mm=re.search(r'(\d+)',u)
        return (1,float(mm.group(1)) if mm else 0.0)
    if re.match(r'^TIVIBU ?SPOR',u) or re.match(r'^TIVIBUSPOR',key):
        mm=re.search(r'TIVIBU ?SPOR ?(\d)',u)
        if mm: n=int(mm.group(1)); return (5,77.0+(n-1))
        if 'SPOR SPOR' in u: return (5,82.0)
        return (5,77.0)
    if re.match(r'^S ?SPORTS?\b',u) and 'SPORT' in u:
        if re.search(r'PLUS|MAC ?SAATI|MACZAMANI',u): 
            mm=re.search(r'(\d+)',u); return (3,241.0+0.01*(int(mm.group(1)) if mm else 0))
        mm=re.match(r'^S ?SPORTS? (\d)',u)
        if mm and mm.group(1)=='2': return (3,241.0)
        if re.search(r'SPORTS? 2\b|SPORT 2',u): return (3,241.0)
        return (3,240.0)
    if re.match(r'^BEIN SPORTS',u) and ('FEED' in u or re.search(r'\b[48]K\b',u)):
        return (0,83.5)
    if key.startswith('FILMBOX'):
        return (2,13.5)
    return None


CATS=['Ulusal','Haber','Spor','Sinema','Dizi','Belgesel / Yaşam','Çocuk','Müzik','Dini','Eğitim','Avrupa / Yurt dışı','Yerel ve diğer','Radyo','Bilgi']
ORD={c:i for i,c in enumerate(CATS)}

ULUSAL={'SHOWTV','SHOW','TRT1','KANALD','ATV','NOW','NOWTV','FOX','STAR','STARTV','TV8','TV85','TV8INT','TV8INTERNATIONAL',
 'KANAL7','TEVE2','A2','A2TV','BEYAZTV','BEYAZ','360','KANAL360','360PLUS','TLC','TLCTV','TRT2','TRTTURK','KRT','KRTTV',
 'BENGUTURK','TRTGENC','TV4','AKITTV','TRTAVAZ','TRTKURDI','CNBCE','UCANKUS','TRT4K','TV5','SHOWMAX'}
R=lambda p:re.compile(p)
RADYO=R(r'\bRADYO\b|\bRADIO\b|\bFM\b|YABANCI M ZIK|TURKE POP|TURKE KLASIK|\bTURKE\b')
EGITIM=R(r'\bEBA\b|ENGLISH CLUB')
DINI=R(r'DIYANET|SEMERKAND|LALEGUL|KUDUS|MESAJ TV|^HZ |ASHABI|MAM EBU|SURELER|AL ZAHRA|AL QURAN|AL SUNNAH|SAUDI|^ILKE TV')
COCUK=R(r'COCUK|CBEEBIES|BABY ?TV|DA VINC|DISNEY|CARTOON|BOOMERANG|MINIKA|MINICA|NICK|CAILLOU|POKEMON|BARBIE|TOM & JERRY|TOM JERRY|PIJAMA|SIRINLER|SEVIMLI DOSTLAR|MOMO|BONUS MASAL|PATRON BEBEK|^MASAL|DUCK TV|ANIMATION|SPACETOON|KELOGLAN|KRAL SAKIR|^PEPEE? TV|^PISI|KUKULI|NILOYA|STOON|SUNGER BOB')
BELGESEL=R(r'DOCU ?SCREEN|NATIONAL GEOGRAPHIC|NAT GEO|BBC EARTH|DISCOVERY|HISTORY|DMAX|BELGESEL|^YABAN|DOCUBOX|DOCU SCREEN|LOVE NATURE|ANIMAL PLANET|ANIMAUX|CHASSE|^OUTDOOR|TARIH TV|STINGRAY|24 KITCHEN|BEIN GURME|BEIN IZ|VIASAT|^TREK')
SPOR=R(r'^BEIN \d|BEIN SPOTS|SPOR|SPORT|EUROSPORT|EXXEN|TIVIBU|TABII|^NBA|FIGHT|AUTOMOTO|^T ?A ?Y( TV)?$|^TAY|\bTJK\b|SATRANC|GALATASARAY|^GS TV|^FB TV|IDMAN|REDBULL|SARAN SPORT')
DIZI=R(r'BEIN SERIES|DIZI ?SMART|EPIC DRAMA|^FX$|FOX CRIME|FOXLIFE')
SINEMA=R(r'SINEMA|MOVIE|CINEMAXIMUM|CINEVERSE|PROTURK|^ENO\b|GLOBAL BOX|FIX CINEMA|HORROR|FILMBOX|^SALON|^MAX\b|YESILCAM|KINGBOX|REAL BOX|ARENA BOX|DREAM BOX|SMART BOX|DUCU BOX|^CINE ?\d|BOX OFFICE|SINEVIZYON|BEIN HOME')
HABER=R(r'HABER|NEWS|\bCNN|\bNTV\b|BLOOMBERG|\bA PARA\b|APARA|SOZCU|\bSZC\b|\bTELE ?1\b|HALK TV|ULKE|ULKETV|TV ?NET|EKOTURK|EKO TURK|EKOL TV|TRT WORLD|AL JAZEERA|FRANCE 24|EURONEWS|\bDHA\b|TBMM|ULUSAL KANAL|FLASH|^TV ?100')
MUZIK=R(r'TRT MUZIK|\bTMB\b|DREAM|NUMBER ?1|NUMBER ONE|\bNR ?1\b|POWER|KRAL TV|KRAL POP|TURKCE POP|TURKISH SILK|\bMTV\b|AKUSTIK|^90 LAR|AHMET KAYA|BARIS MANCO|CENGIZ KURTOGLU|FERDI|IBRAHIM|MAHSUN|SELDA|SEZEN|TARKAN|YILDIZ TILBE|ZERRIN|TATLISES|MUSLUM GURSES|RETRO|TURK ROCK|VINTAGE MUSIC|FASIL|SLOW KARADENIZ|REDBOX|MUSIC|MUZIK|^CEM TV')
AVRUPA=R(r'AVRUPA|EUROPA|^EURO D$|EURO STAR|EUROSTAR|TGRT EU|^SHOW TURK|^MC EU|GERMANY|VIYANA|TRT ARABI')

def classify(r):
    key=r['key']; u=r['u']; tier=r['tier']; num=r['num']
    if key=='KRALPOP': return 'Müzik'
    if key in ('BILGILENDIRME','TELEGRAMGRUPLINKI'): return 'Bilgi'
    if key=='TRT3': return 'Spor'
    if key=='TYTTURK': return 'Haber'
    if key=='FMTV': return 'Müzik'
    if key=='DGNTV': return 'Avrupa / Yurt dışı'
    if key in ('24','24TV','24HABER','KANAL24','TV100','TELE1','ULUSALKANAL','ULUSALTV'): return 'Haber'
    if key in ULUSAL: return 'Ulusal'
    if RADYO.search(u) and not key.startswith('KRALTV'): return 'Radyo'
    if tier==0 and 401<=num<600: return 'Radyo'
    for rx,c in ((EGITIM,'Eğitim'),(DINI,'Dini'),(COCUK,'Çocuk'),(BELGESEL,'Belgesel / Yaşam'),(SPOR,'Spor'),(DIZI,'Dizi'),(SINEMA,'Sinema')):
        if rx.search(u): return c
    if tier==0 and 224<=num<=231.5: return 'Avrupa / Yurt dışı'
    if tier==0 and num>=600: return 'Yerel ve diğer'
    if tier==0 and 31<=num<100 and not (RADYO.search(u)): return 'Haber'
    for rx,c in ((AVRUPA,'Avrupa / Yurt dışı'),(HABER,'Haber'),(MUZIK,'Müzik')):
        if rx.search(u): return c
    return 'Yerel ve diğer'


# ---------------------------------------------------------------- ana akış
def natkey(s):
    return [(0, int(x), '') if x.isdigit() else (1, 0, x) for x in re.findall(r'\d+|\D+', s)]


def fetch(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; playlist-updater)'})
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:  # noqa
            last = e
            time.sleep(5 * (i + 1))
    raise SystemExit('JSON indirilemedi: %s' % last)


def extinf(x, group):
    return ('#EXTINF:-1 tvg-id="%s" tvg-name="%s" tvg-logo="%s" group-title="%s",%s'
            % (x['tvg_id'], x['name'], x['logo'], group, x['name']))


def match(raw):
    """Kanal adını çözümler: (toks, q4k, key, hit) ; hit = (tier, num) ya da None."""
    toks, q4k, feed = clean(raw)
    key = tokens_to_keys(toks)
    hit = special(raw, toks, key)
    if not hit:
        hit = alias.get(key)
    if not hit and key.endswith('TV') and key[:-2] in alias:
        hit = alias[key[:-2]]
    if not hit and (key + 'TV') in alias:
        hit = alias[key + 'TV']
    return toks, q4k, key, hit


def identity(x):
    """Aynı grup içinde aynı kanalı tanımlayan anahtarlar."""
    raw = x['name']
    if x['group'] == 'Turkey':
        toks, q4k, key, hit = match(raw)
        ids = {('k', key)}
        # Digiturk/D-Smart vb. listelerle eşleşen kanallar, farklı yazımlarına rağmen aynı kanal sayılır.
        # (feed / Exxen / Tivibu gibi kural tabanlı eşleşmeler birden çok kanalı kapsadığı için hariç.)
        if hit and not special(raw, toks, key):
            ids.add(('a', hit))
        return ids
    n = re.sub(r'\s*\(\d+\)\s*$', '', raw).upper()
    n = re.sub(r'\b(HD|FHD|UHD|SD|HEVC|RAW|H265|H264|4K|8K)\b', '', n)
    return {('k', re.sub(r'[^A-Z0-9]', '', n))}


def drop_duplicate_ones(items):
    """(1) ile biten kanalı, aynı grupta (7)/(6) karşılığı varsa at; yoksa koru."""
    ends1 = lambda x: re.search(r'\(1\)\s*$', x['name'])
    have = collections.defaultdict(set)
    for x in items:
        if not ends1(x):
            have[x['group']] |= identity(x)
    out = []
    for x in items:
        if ends1(x) and (identity(x) & have[x['group']]):
            continue
        out.append(x)
    return out


def build(items):
    items = drop_duplicate_ones(items)                                          # kural 1
    rows = []
    for x in items:
        if x['group'] != 'Turkey':
            continue
        raw = x['name']
        toks, q4k, key, hit = match(raw)
        tier, num = hit if hit else (9, 0.0)
        r = dict(tier=tier, num=num, q=qrank(raw, toks, q4k), idx=len(rows), key=key, raw=raw, x=x,
                 u=' '.join(t for t in toks if t not in QUAL or (t == '4K' and key == 'TRT4K')))
        r['cat'] = classify(r)
        rows.append(r)

    def skey(r):
        b = (ORD[r['cat']],)
        if r['tier'] == 9:
            return b + (9, 0.0, natkey(r['key']), r['q'], r['idx'])
        return b + (r['tier'], r['num'], [], r['q'], r['idx'])
    rows.sort(key=skey)

    lines = ['#EXTM3U']
    done = False
    for x in items:
        if x['group'] == 'Turkey':
            if not done:
                done = True
                for r in rows:
                    sub = 'Bilgilendirme' if r['cat'] == 'Bilgi' else r['cat']
                    lines.append(extinf(r['x'], 'Turkey - ' + sub))
                    lines.append(r['x']['url'])
            continue
        lines.append(extinf(x, x['group']))
        lines.append(x['url'])
    return lines, rows, len(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', help='yerel JSON dosyası (verilmezse adresten indirilir)')
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--url', default=URL)
    a = ap.parse_args()
    if a.input:
        with open(a.input, encoding='utf-8') as f:
            data = json.load(f)
    else:
        data = fetch(a.url)
    if not isinstance(data, list) or len(data) < MIN_CHANNELS or not all(
            isinstance(x, dict) and {'group', 'name', 'url'} <= set(x) for x in data):
        raise SystemExit('Beklenmeyen JSON (kanal sayısı: %s); dosya değiştirilmedi.' % (len(data) if hasattr(data, '__len__') else '?'))
    for x in data:
        x.setdefault('tvg_id', '')
        x.setdefault('logo', '')
    lines, rows, kept = build(data)
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    cnt = collections.Counter(r['cat'] for r in rows)
    print('Gelen: %d | kopya (1) kanallar silindikten sonra: %d | Turkey: %d' % (len(data), kept, len(rows)))
    print(', '.join('%s: %d' % (c, cnt[c]) for c in CATS if cnt[c]))
    print('Yazıldı:', a.out)


if __name__ == '__main__':
    main()
