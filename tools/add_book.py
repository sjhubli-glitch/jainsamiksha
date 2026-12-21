#!/usr/bin/env python3
"""नई किताब जोड़ना:
  python3 tools/add_book.py --slug mahavirashtak --title "महावीराष्टक" --subtitle "सरल विवेचन" --pdf किताब.pdf [--docx किताब.docx]
ज़रूरी औज़ार: pdftoppm, pdftotext (poppler), PIL (pillow). PDF 25MB से बड़ी हो तो भी चलेगा, क्योंकि PDF पर भी 25MB की सीमा है (अगर बड़ी हो तो पहले छोटी करें)।
--docx देने पर पाठ/आवाज़ साफ़ बनती है (PDF के पाठ में कभी-कभी "के वल" जैसे खाली स्थान आते हैं)।
"""
import argparse,json,os,re,shutil,subprocess,html,bisect
ap=argparse.ArgumentParser()
ap.add_argument('--slug',required=True);ap.add_argument('--title',required=True);ap.add_argument('--subtitle',default='')
ap.add_argument('--pdf',required=True);ap.add_argument('--docx');ap.add_argument('--width',type=int,default=900);ap.add_argument('--skip-images',action='store_true')
a=ap.parse_args()
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d=os.path.join(root,'books',a.slug);os.makedirs(os.path.join(d,'pages'),exist_ok=True)
shutil.copy(a.pdf,os.path.join(d,'book.pdf'))
if not a.skip_images:
  for f in os.listdir(os.path.join(d,'pages')):os.remove(os.path.join(d,'pages',f))
  subprocess.run(['pdftoppm','-jpeg','-jpegopt','quality=72','-scale-to-x',str(a.width),'-scale-to-y','-1',a.pdf,os.path.join(d,'pages','p')],check=True)
for f in os.listdir(os.path.join(d,'pages')):  # viewer 3 अंकों वाले नाम (p-001.jpg) माँगता है
    m=re.fullmatch(r'p-(\d+)\.jpg',f)
    if m and len(m.group(1))!=3:os.rename(os.path.join(d,'pages',f),os.path.join(d,'pages','p-%03d.jpg'%int(m.group(1))))
n=len(os.listdir(os.path.join(d,'pages')))
info=subprocess.run(['pdfinfo',a.pdf],capture_output=True,text=True).stdout
m=re.search(r'Page size:\s+([\d.]+) x ([\d.]+)',info);ratio=float(m.group(2))/float(m.group(1)) if m else 1.414
from PIL import Image
if not a.skip_images:
    im=Image.open(os.path.join(d,'pages','p-001.jpg')).convert('RGB');im.thumbnail((500,700));im.save(os.path.join(d,'cover.jpg'),quality=80)
def ptext(i):
    t=subprocess.run(['pdftotext','-f',str(i),'-l',str(i),a.pdf,'-'],capture_output=True,text=True).stdout
    return [l.strip() for l in t.replace('\f','').split('\n') if l.strip() and not re.fullmatch(r'[०-९0-9]+',l.strip())]
res=[]
if a.docx:
    import zipfile
    xml=zipfile.ZipFile(a.docx).read('word/document.xml').decode('utf8')
    def para_info(pxml):
        ppr=re.search(r'<w:pPr>.*?</w:pPr>',pxml,flags=re.S);ppr=ppr.group() if ppr else ''
        kind=''
        if '<w:pBdr>' in ppr or '<w:shd' in ppr: kind='q'
        if re.search(r'<w:pStyle w:val="(Heading|Title)',ppr): kind='h'
        elif '<w:keepNext' in ppr and not kind: kind='h'
        out=''
        for r in re.findall(r'<w:r>.*?</w:r>|<w:r [^>]*>.*?</w:r>',pxml,flags=re.S):
            t=html.unescape(''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>',r)))
            if not t: continue
            rp=re.search(r'<w:rPr>.*?</w:rPr>',r,flags=re.S);rp=rp.group() if rp else ''
            bold=bool(re.search(r'<w:b/>|<w:b w:val="(1|true)"',rp))
            out+=('\x01'+t+'\x02') if bold else t
        out=out.replace('\x02\x01','')
        plain=re.sub(r'[\x01\x02]','',out).strip()
        if not plain: return None
        if kind=='h' and len(plain)>140: kind=''
        return kind,out.strip()
    paras=[]
    for m in re.finditer(r'<w:p[ >].*?</w:p>',xml,flags=re.S):
        pi_=para_info(m.group())
        if pi_: paras.append(pi_)
    norm=lambda s:re.sub(r'[\s\u200b-\u200d\ufeff\x01\x02]','',s)
    stream='';offs=[]
    for i in range(1,n+1):
        offs.append(len(stream));stream+=norm(''.join(ptext(i)))
    out=[[] for _ in range(n)];ptr=0
    def esc(s):
        s=s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
        return s.replace('\x01','<b>').replace('\x02','</b>')
    for pi,(kind,p) in enumerate(paras):
        cur=None;pieces=[]
        parts=re.split(r'([।॥?!]\x02?)\s+',p);sents=[]
        for k in range(0,len(parts),2):
            s=parts[k]+(parts[k+1] if k+1<len(parts) else '')
            if s.strip(): sents.append(s)
        openb=False;fixed=[]
        for s in sents:
            if openb: s='\x01'+s
            openb=s.count('\x01')>s.count('\x02')
            if openb: s=s+'\x02'
            fixed.append(s)
        for s in fixed:
            key=norm(s)[:16];pos=stream.find(key,ptr) if len(key)>=5 else -1
            if pos<0 or pos-ptr>3000:pg=cur or max(1,bisect.bisect_right(offs,ptr))
            else:ptr=pos+len(key);pg=bisect.bisect_right(offs,pos)
            pieces.append((pg,s));cur=pg
        for pg,s in pieces:
            L=out[pg-1]
            if L and L[-1][0]==pi:L[-1][2]+=' '+s
            else:L.append([pi,kind,s])
    res=[[('§'+k+'|' if k else '')+esc(b) for _,k,b in L] for L in out]
else:
    for i in range(1,n+1):
        paras=[];cur=[]
        for l in ptext(i):cur.append(l)
        res.append([' '.join(cur)] if cur else [])
json.dump(res,open(os.path.join(d,'pages.json'),'w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
bj=os.path.join(root,'books.json');L=json.load(open(bj,encoding='utf8')) if os.path.exists(bj) else []
entry={"slug":a.slug,"title":a.title,"subtitle":a.subtitle,"pages":n,"ratio":round(ratio,4)}
idx=[i for i,b in enumerate(L) if b['slug']==a.slug]
if idx: L[idx[0]]=entry   # पुरानी किताब अपनी जगह पर ही बदलती है
else: L.append(entry)
json.dump(L,open(bj,'w',encoding='utf8'),ensure_ascii=False,indent=1)
print('जुड़ गई:',a.slug,n,'पन्ने। अब git add -A; git commit; git push करें।')
