#!/usr/bin/env python3
"""Read the "list of active ODA loans" annexes of the DEPDev/NEDA ODA Portfolio Reviews.

usage: python3 extract_annexes.py <ODA source folder> <work folder>

The source folder holds one folder per report year (2001 to 2025). Writes
<work>/raw.json (rows as printed) and <work>/fin.json (2023 and 2024 financials).
Run build_loans.py on the same work folder next. CY 2025 has its own extractor,
extract_2025.py. Needs pdfplumber, openpyxl and pdftotext.
"""
import pdfplumber,re,json,sys,datetime,openpyxl,logging,subprocess,zipfile
from pathlib import Path
logging.disable(50)
SRC,WORK=Path(sys.argv[1]),Path(sys.argv[2])
FILES={2006:'Annex-1-B*',2007:'Annex-1-B*',2008:'Annex-1-B*',2009:'Annex-1-B*',2010:'Annex-3-A*',2011:'Annex-3-A*',2012:'Annex-2-A*',
 2013:'Annex-2-C*',2014:'Annex-2-C*',2015:'*Annexes.pdf',2019:'Annex-2-F*',2020:'Annex-2-F*',2021:'Annex-2-G*',2022:'Annex-2-A*'}
def source(y,annex='2-A'):
    if y in FILES: return next((SRC/str(y)).glob(FILES[y]))
    out=WORK/f'annexes-{y}'
    if not out.exists(): zipfile.ZipFile(next((SRC/str(y)).glob('*ANNEXES.zip'))).extractall(out)
    return next(f for f in out.rglob(f'Annex {annex}*.pdf') if '__MACOSX' not in f.parts)
# Left edge of each column, in points, for the annexes whose tables have no cell borders.
COL={
2006:dict(id=0,title=92,dp=345,ia=390,eff=455,close=508,rev=556,amt=603,canc=645,net=705),
2007:dict(id=0,title=102,dp=327,ia=370,eff=440,close=488,rev=531,amt=575,canc=640,net=685),
2008:dict(id=0,title=66,dp=305,ia=355,eff=402,close=456,rev=506,amt=565,canc=615,net=675),
2009:dict(id=0,title=80,dp=305,ia=355,eff=405,close=465,rev=530,amt=590,canc=645,net=698),
2010:dict(no=0,id=55.5,title=91,dp=325,ia=374,sign=412,eff=460,close=508,rev=555,amt=602,canc=655,net=705),
2011:dict(no=0,id=57,title=99,ia=338,sign=378,eff=429,close=481,rev=532,amt=583,canc=645,net=690),
2020:dict(no=0,id=106,title=196,sign=396,eff=492,close=592,rev=692,net=800),
2021:dict(no=0,id=74,title=138,ia=285,area=345,sign=425,eff=495,close=565,rev=640,net=715),
2022:dict(no=0,id=44,title=80,desc=212,covid=438,ia=462,area=541,sign=602,eff=657,close=713,net=770),
2023:dict(id=0,title=60,desc=127,ia=358,area=408,sign=464,eff=510,close=556,rev=600,net=645,status=698),
2024:dict(no=0,title=31,desc=132,ia=308,area=364,sign=410,eff=465,close=526,rev=582,latest=636,ge=688,net=716,status=768),
}
HEAD=re.compile(r"^(\d+\s+)?(total|adb|goj-jbic|goj-jica|jica|japan|goj|wb|world bank|others?( sources)?|other sources|china|france( ?\(afd\))?|italy|korea( ?\(kexim-edcf\))?|ifad|aiib|austria|ofid|asian development bank|asian infrastructure investment bank|international fund for agricultural development|opec fund for international development|prog ?ram( loans?)?|project( loans?)?|closed|ongoing|newly[- ]?(signed|effective)|fully-? ?availed|cancelled|grand total)(\s+[\d,.()\- ]+)?$",re.I)
NUM=re.compile(r'^\(?[\d,]*\.?\d+\)?$')
def lines(chars):
    """cluster chars into text lines -> [(top,x0,text)]"""
    chars=sorted(chars,key=lambda c:(c['top']+c['bottom'])/2); out=[];cur=[]
    for c in chars:
        m=(c['top']+c['bottom'])/2
        if cur and m-ref>max(1.8,c['size']*.35): out.append(cur);cur=[]
        if not cur: ref=m
        cur.append(c)
    if cur: out.append(cur)
    res=[]
    for l in out:
        l.sort(key=lambda c:c['x0']); s='';px=None
        for c in l:
            if px is not None and c['x0']-px>c['size']*.13 and not s.endswith(' '): s+=' '
            s+=c['text'];px=c['x1']
        if s.strip(): res.append((sum((c['top']+c['bottom'])/2 for c in l)/len(l),min(c['x0'] for c in l if c['text'].strip()),re.sub(r'\s+',' ',s).strip()))
    return res
def band_edges(p,y):
    if y<2020: return [0,p.height]
    e=set()
    for r in p.rects+p.lines:
        if r['width']>100: e|={r['top'],r['bottom']}
    e=sorted(e|{0,p.height}); o=[e[0]]
    for v in e[1:]:
        if v-o[-1]>3:o.append(v)
    return o
def pdf(y):
    cols=COL[y]; names=sorted(cols,key=cols.get); recs=[];heads=[]
    cur={}
    with pdfplumber.open(source(y)) as d:
        for pn,p in enumerate(d.pages):
            edges=band_edges(p,y)
            chars=[c for c in p.chars if c['text'].strip()]; hs=[]
            for t,x,txt in lines(chars):
                m=HEAD.match(txt)
                if m and not re.search(r'no\.|\(us|title',txt,re.I): hs.append((t,m.group(2).lower())); chars=[c for c in chars if abs((c['top']+c['bottom'])/2-t)>1.7]
            P={n:[] for n in names}
            for c in chars:
                n=[k for k in names if cols[k]<=c['x0']+.5][-1]; P[n].append(c)
            L={n:lines(P[n]) for n in names}
            hdr=0
            # header bottom: below the last header line containing 'Date'/'USD'/ 'Commitment'
            for n in names:
                for t,_,s in L[n]:
                    if t<p.height*.36 and re.search(r'\b(Date|date|USD\)|\(US\$M\)|Closing|Commitment|Title|title|Amount|Element|Status)\b|USD|coverage|Coverage',s) and n not in('title','desc','area') : hdr=max(hdr,t)
            nd=[t for t,_,s in L['net'] if NUM.match(s.replace(' ',''))]
            for a,b in zip(edges,edges[1:]):
                B={n:[l for l in L[n] if max(a,hdr+2)<=l[0]<b] for n in names}
                anchors=[]
                for t,x,s in B['net']:
                    v=s.replace(' ','')
                    if not NUM.match(v) and v!='-': continue
                    near=lambda n,tol=6:[q for q in B.get(n,[]) if abs(q[0]-t)<tol]
                    if near('sign') or near('eff') or near('close') or near('ia') and near('id'): anchors.append(t)
                if not anchors:
                    # heading or continuation
                    allt=sorted((t,x,s,n) for n in names for t,x,s in B[n])
                    if y>=2020:
                        hx={2020:100,2021:74,2022:60,2023:60,2024:31}[y]
                        txt=' '.join(s for t,x,s,n in allt if n in('no','id','title'))
                        long=[s for t,x,s,n in allt if n=='desc']
                        if allt and not long and len(txt)<60 and not re.match('Annex|Page|CY ',txt): heads.append((len(recs),pn+1,txt))
                        elif recs:
                            for n in ('title','desc','area','ia','id'):
                                for t,x,s in B.get(n,[]):
                                    if not re.match(r'Page \d|Annex',s): recs[-1][n]=(recs[-1].get(n,'')+' '+s).strip()
                    else:
                        for t,x,s,n in allt:
                            if n in('id','no') : heads.append((len(recs),pn+1,s))
                    continue
                rs=[{'y':y,'page':pn+1,'n':len(recs)+i,'t':anchors[i]} for i in range(len(anchors))]
                sep=[(u+v)/2 for u,v in zip(anchors,anchors[1:])]
                for n in names:
                    for t,x,s in B[n]:
                        i=min(range(len(anchors)),key=lambda i:abs(anchors[i]-t))
                        dist=abs(anchors[i]-t)
                        if y in(2006,2007,2009,2011) and n=='title' and dist>3:
                            al=[any(abs(q[0]-u)<3 for q in B['title']) for u in anchors]
                            prev=[k for k in range(len(anchors)) if anchors[k]<t]
                            un=[k for k in range(len(anchors)) if not al[k] and abs(anchors[k]-t)<8]
                            if un: i=min(un,key=lambda k:abs(anchors[k]-t)); al=[False]*len(al); dist=abs(anchors[i]-t)
                            if al[i] and prev and al[prev[-1]] : i=prev[-1]; dist=abs(anchors[i]-t)
                            elif al[i]:
                                e=[k for k in range(len(anchors)) if not al[k]]
                                if e: i=min(e,key=lambda k:abs(anchors[k]-t)); dist=abs(anchors[i]-t)
                        if y<2020:
                            if n in('id','no') and dist>4 or n not in('title','id','no') and dist>5.5:
                                if n in('id','no'):
                                    k=sum(1 for q in anchors if q<t); heads.append((len(recs)+k,pn+1,s)); 
                                continue
                            if n=='title' and dist>12: heads.append((-1,pn+1,'STRAY '+s)); continue
                        if n in('net','amt','canc','ge'): s=s.replace(' ','')
                        rs[i].setdefault('_',[]).append((n,t,s))
                for r in rs:
                    for n,t,s in sorted(r.pop('_'),key=lambda q:q[1]):
                        r[n]=(r.get(n,'')+' '+s).strip()
                recs+=[r for r in rs if r.get('ia') or r.get('id')]
            for r in recs:
                if r['page']!=pn+1: continue
                c=dict(cur)
                for t,h in hs:
                    if t<r['t']: ctx(c,h)
                r.update(c)
            for t,h in hs: ctx(cur,h)
    return recs,heads
def ctx(c,h):
    h=h.strip()
    if re.match('prog ?ram',h): c['kind']='Program';c.pop('st',0)
    elif h.startswith('project'): c['kind']='Project';c.pop('st',0)
    elif re.match('closed|ongoing|newly|fully|cancelled',h): c['st']=h
    elif 'total' in h: pass
    else: c['hdp']=h;c.pop('st',0)
def tables(y):
    recs=[];heads=[]
    cn={2012:'id title dp ia net sign eff close rev',2015:'id title dp ia net sign eff close rev',
        2019:'no id title dp ia net sign eff close rev'}[y].split()
    with pdfplumber.open(source(y)) as d:
        pages=d.pages[5:10] if y==2015 else d.pages
        for p in pages:
            if y==2015 and not re.search('List of Active Loans',d.pages[5].extract_text()): sys.exit('2015')
            for t in p.extract_tables():
                if len(t[0])!=len(cn): print('SKIP',y,p.page_number,len(t),len(t[0]),t[0][:4]); continue
                for r in t:
                    r=[re.sub(r'\s+',' ',(c or '')).strip() for c in r]; rec=dict(zip(cn,r))
                    if re.fullmatch(r'[\d,.]+',rec['net'].replace(' ','')) and (rec['title'] and (rec['id'] or rec['dp' if 'dp' in rec else 'ia'])) : recs.append({'y':y,'page':p.page_number,'n':len(recs),**rec})
                    else: heads.append((len(recs),p.page_number,' | '.join(x for x in r if x)[:110]))
    return recs,heads
def xlsx(y):
    ws=openpyxl.load_workbook(source(y),data_only=True).active; recs=[];heads=[]
    for r in ws.iter_rows(values_only=True):
        r=list(r[:9]); f=lambda v:v.strftime('%Y-%m-%d') if isinstance(v,datetime.datetime) else re.sub(r'\s+',' ',str(v)).strip() if v is not None else ''
        rec=dict(zip('id title dp ia net sign eff close rev'.split(),map(f,r)))
        if isinstance(r[4],(int,float)) and rec['title'] and rec['dp']: recs.append({'y':y,'n':len(recs),**rec})
        elif any(r): heads.append((len(recs),0,' | '.join(f(x) for x in r if x is not None)[:110]))
    return recs,heads
def financials(y):
    """Annex 3-A/3-B rows: loan ID, partner, signing date and the amounts at the end of the line."""
    rows=[]
    for annex in ('3-A','3-B'):
        text=subprocess.run(['pdftotext','-layout',source(y,annex),'-'],capture_output=True,text=True,check=True).stdout
        for l in text.splitlines():
            m=re.match(r'\s*(\d{1,3})\s+(\S.*?)\s+(\S+)\s+(Multilateral|Bilateral)\s+(.*)$',l)
            if not m: continue
            tail=m.group(5); d=list(re.finditer(r'\d{1,2}-[A-Z][a-z]{2}-\d\d|N/A|TBD',tail))
            nums=[float(x.replace(',','').replace(' ','')) for x in re.findall(r'-?\d[\d,]* ?\d*\.?\d*(?=\s|$|%)',tail[d[-1].end():])]
            rows.append(dict(head=m.group(2),dp=m.group(3),sign=d[0].group(),nums=nums))
    return rows
if __name__=='__main__':
    allr={}
    for y in list(range(2006,2016))+list(range(2019,2025)):
        r,h=(pdf if y in COL else xlsx if y in(2013,2014) else tables)(y)
        for q in r:
            v=re.sub(r'[,() ]','',q['net']).replace('-','0')
            try: q['netv']=float(v)
            except ValueError: print('BAD',y,q.get('id'),v,q.get('title')); q['netv']=0
        allr[y]=dict(recs=r,heads=h)
        print(y,len(r),'sum',round(sum(q['netv'] for q in r),2))
    WORK.mkdir(parents=True,exist_ok=True)
    json.dump(allr,open(WORK/'raw.json','w'))
    json.dump({y:financials(y) for y in(2023,2024)},open(WORK/'fin.json','w'))
