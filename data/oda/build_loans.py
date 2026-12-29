#!/usr/bin/env python3
"""Clean the extracted ODA loan lists and write the portal's loans data.

usage: python3 build_loans.py <work folder of extract_annexes.py>

Writes public/data/oda/loans.json, descriptions.json and aggregates/yearly_totals.json.
See README.md for what is corrected and what the source does not say.
"""
from pathlib import Path
import json,re,csv,datetime as dt,difflib,sys,collections
HERE=Path(__file__).parent; WORK=Path(sys.argv[1]); OUT=HERE.parent.parent/'public/data/oda'
raw=json.load(open(WORK/'raw.json')); fin=json.load(open(WORK/'fin.json'))
C25=list(csv.DictReader(open(HERE/'loans_2025.csv')))
def date(s):
    s=(s or '').strip()
    for f in('%d-%b-%y','%d-%b-%Y','%m/%d/%Y','%Y-%m-%d'):
        try:
            d=dt.datetime.strptime(s,f).date()
            if d.year>2060: d=d.replace(year=d.year-100)
            return d.isoformat()
        except ValueError: pass
    return None
IDFIX={('2019','90220-PH'):'9022-PH',('2010','A-2005658'):'A-200565887',('2010','AI-2001 65'):'AI-2001 65 951',('2010','PH2003090'):'PH20030908',('2011','PH2003090'):'PH20030908',
 ('2010','France B15'):'France B150A',('2010','BMZ-20016'):'BMZ-200165960',('2010','A-2001659'):'A-200165951',('2010','A-2006651'):'A-200665109',('2011','A-2006651'):'A-200665109'}
def partner(p,i=''):
    p=(p or '').lower().strip(); j=i.lower()
    M=[('adb|asian dev','ADB'),('aiib|asian infra','AIIB'),('goj|jica|japan|jbic|jexim','Japan'),('^wb|world bank|ibrd','World Bank'),('china|chn','China'),('france|rench|afd|bnp|natixis','France'),
       ('korea|edcf|kexim','Korea'),('ifad|international fund','IFAD'),('opec|ofid','OFID'),('germany|kfw|bmz','Germany'),('ital','Italy'),('austria','Austria'),('spain','Spain'),('netherl','Netherlands'),
       ('kuwait|kfaed','Kuwait'),('saudi|sfd','Saudi Arabia'),('ndf|nordic','NDF'),('finland','Finland'),('belgi','Belgium'),('sida|swed','Sweden'),('uk|united k','United Kingdom'),('denmark','Denmark'),('australia','Australia'),('ctf|clean tech','Clean Technology Fund')]
    for r,n in M:
        if re.search(r,p): return n
    for r,n in M[4:]+[('^jexim','Japan')]:
        if re.search(r,j): return n
    if re.match(r'phl-?\d',j): return 'Korea'
    if re.match(r'chi-?\d',j): return 'China'
    if re.match(r'(1224|1225|1446)p',j): return 'OFID'
    if re.match(r'(a|ai|bmz|kfw)-?\d|200[67]',j): return 'Germany'
    if re.match('ph2003',j): return 'Netherlands'
    if re.match(r'749|767',j): return 'IFAD'
    return p.title() or None
def key(i,p):
    s=re.sub(r'\s+','',i or '').upper()
    if p=='ADB':
        m=re.match(r'(\d{4})-?PHI?(\(SF\))?',s)
        if m: return f'adb-{m[1]}'+('-sf' if m[2] else '')
    if p=='World Bank':
        m=re.match(r'(?:PH-?)?(\d{4,5})(?:-PH)?(?:\((\d)\))?$',s)
        if m: return f'wb-{m[1]}'+(f'-{m[2]}' if m[2] else '')
        m=re.search(r'TA?F?A?\D*(\d{4,5})',s)
        if m: return f'wb-tf{m[1]}'
    if p in('IFAD','OFID'):
        m=re.search(r'(\d{10}|\d{3,4})',s)
        if m: return f'{p.lower()}-{m[1]}'
    return re.sub(r'[^a-z0-9]+','-',s.lower()).strip('-')
norm=lambda t:re.sub(r'[^a-z0-9]+',' ',t.lower().replace("dev't",'development').replace('mgt.','management')).strip()
sim=lambda a,b:difflib.SequenceMatcher(None,norm(a),norm(b)).ratio()
ST={'closed':'Closed','ongoing':'Ongoing','fully-availed':'Fully availed','cancelled':'Cancelled','canceled':'Cancelled','new':'New'}
def status(s):
    s=(s or '').lower().strip()
    return ST.get(s) or ('New' if s.startswith('newly') else 'Fully availed' if s.startswith('fully') else None)
ALL=['NCR','CAR','NIR','I','II','III','IV-A','IV-B','V','VI','VII','VIII','IX','X','XI','XII','XIII','BARMM']
odd=set()
AGENCY={'DPWH -':'DPWH','ASFPD- FMO':'ASFPD-FMO','Lanao del Norte':'PGLDN','Lanao del Norte Pro':'PGLDN'}
def regions(s):
    if not s: return []
    if re.search('nation|all region',s,re.I): return ['Nationwide']
    s=re.sub(r'-\s+','-',s).upper()
    for w in('BARMM','CARAGA','CAR'): s=re.sub(r'\s*'.join(w),w,s)
    s=re.sub(r'IV\s*-\s*([AB])',r'IV-\1',s).replace('REGION','')
    s=re.sub('PAGE \\d+','',s)
    o=[]
    for t in re.split(r'[,;/&]|\bAND\b',s):
        t=re.sub(r'\s+','',t.strip(' .')); t={'CARAGA':'XIII','ARMM':'BARMM','METROMANILA':'NCR','IV':'IV-A','MIMAROPA':'IV-B','IVA':'IV-A','IVB':'IV-B','CALABARZON':'IV-A'}.get(t,t)
        if t in ALL: o.append(t)
        elif t: odd.add((t,s))
    return sorted(set(o),key=ALL.index)
rows=[]
for y,b in raw.items():
    if y=='2025': continue
    for r in b['recs']:
        i=IDFIX.get((y,r.get('id','').strip()),r.get('id','').strip()); t=re.sub(r'\s+',' ',r['title']).strip()
        ia=re.sub(r'\s+\d+$','',r.get('ia','')).strip()
        if y=='2020':
            m=re.search(r'\s*/\s*([^/]+)$',t)
            if m: ia,t=m[1].strip(),t[:m.start()]
        if y=='2011': t=re.sub('/OFID$','',t)
        if y=='2014': t=re.sub(r'\s+1$','',t) if not re.search(r'(Subprogram|Phase|Component) 1$',t) else t
        t=re.sub(r'\bsystem- wide','system-wide',re.sub(r'(\w)- (?=[a-z])',r'\1-',t))
        i=re.sub(r'- (?=PH)','-',i) if y=='2022' else i
        i=re.sub(r'(?<=[A-Z\d]) (?=\d\d-PH$)','',i) if y=='2022' else i
        p=partner(r.get('dp') or r.get('hdp'),i)
        x=dict(year=int(y),loan_id=i,title=t,partner=p,agency=ia or None,kind=r.get('kind'),status=status(r.get('status') or r.get('st')),
          regions=regions(r.get('area')),signed=date(r.get('sign')),effective=date(r.get('eff')),closing=date(r.get('close')),revised_closing=date(r.get('rev')),
          net=round(r['netv'],2),availed=None,sector=None,desc=re.sub(r'(\w)- (?=[a-z])',r'\1-',r.get('desc','')).strip() or None,page=r.get('page'))
        if y=='2015': x['effective']=None
        rows.append(x)
def f(v): return round(float(v),2) if v not in('',None) else None
for r in C25:
    rows.append(dict(year=2025,loan_id=r['loan_id'],title=r['title'],partner=partner(r['development_partner'],r['loan_id']),agency=r['main_agency'] or r['implementing_agencies'],kind=r['loan_type'].title(),
      status=status(r['status']),regions=regions(r['regions'].replace(';',',')),signed=r['signing_date'] or None,effective=r['effectivity_date'] or None,closing=r['original_closing_date'] or None,
      revised_closing=r['revised_closing_date'] or None,net=f(r['net_commitment_usd_m']),availed=f(r['cumulative_availment_usd_m']),sector=r['sector'] or None,desc=r['description'] or None,page=int(r['source_page'])))
by=collections.defaultdict(list)
for r in rows: by[r['year']].append(r)
# 2008/2010 titles wrap across rows in the PDF; the neighbouring year prints the same loan's title cleanly
for y,ns in((2008,(2009,2007)),(2010,(2011,2009)),(2006,(2007,))):
    for r in by[y]:
        for n in ns:
            m=[q for q in by[n] if key(q['loan_id'],q['partner'])==key(r['loan_id'],r['partner']) and q['loan_id']]
            if m and sim(m[0]['title'],r['title'])<.93:
                r['title']=m[0]['title']; break
            elif m: break
def match(r,cands,need=.6):
    b=None
    for c in cands:
        s=sim(r['title'],c['title'])+(.6 if c['signed']==r['signed'] else 0)+(.3 if abs((c['net'] or 0)-(r['net'] or 0))<.02 else 0)+(.15 if c['partner']==r['partner'] else 0)
        if not b or s>b[0]: b=(s,c)
    return b
# 2024 Annex 2-A prints no loan IDs: take them from Annex 3-A/3-B
F=[]
for q in fin['2024']:
    m=re.match(r'(CPH \d+ \d\d ?R?|PD 0023-PHL|(?:GCL|PBC)\d{11}|\S+(?: \(\d\))?)\s*(.*)',q['head'])
    F.append(dict(loan_id=m[1],title=m[2],signed=date(q['sign']),net=(q['nums'] or [None])[0],partner=partner(q['dp'],m[1]),nums=q['nums']))
used=[]
for r in by[2024]:
    b=max(((sim(r['title'][:len(q['title'])+3],q['title'])+(.6 if q['signed']==r['signed'] else 0)+(.6 if q['net'] is not None and abs(q['net']-r['net'])<.02 else 0),n) for n,q in enumerate(F) if n not in used))
    if b[0]<1.2: print('NOID 2024',b,r['title'],r['signed'],r['net'],F[b[1]]['loan_id']); r['loan_id']=''; continue
    used.append(b[1]); q=F[b[1]]; r['loan_id']=q['loan_id']; r['partner']=q['partner']
    n=q['nums']
    if len(n)==7 and abs(n[0]-r['net'])<.02 and n[0] and abs(n[4]/n[0]*100-n[5])<.2: r['availed']=n[4]
print('unused 2024',[F[i]['loan_id'] for i in range(len(F)) if i not in used])
for q in fin['2023']:
    n=q['nums']
    if len(n) in(4,5) and n[0] and abs(n[1]/n[0]*100-n[3])<.2:
        m=re.match(r'(\d{4,5}-PHI?|PH-?[PC]\d+|PHL-\d+|L\d{4}A)',q['head'])
        if m:
            c=[r for r in by[2023] if r['loan_id'].replace(' ','')==m[1] and abs(r['net']-n[0])<.02]
            if len(c)==1: c[0]['availed']=n[1]
# 2021 Annex 2-G prints IDs against the wrong titles
n=0
P21=by[2022]+by[2020]
for r in by[2021]: r['printed_id']=r['loan_id']; r['loan_id']=''
pairs=sorted(((match(r,[c])[0],i,j) for i,r in enumerate(by[2021]) for j,c in enumerate(P21) if sim(r['title'],c['title'])>.5 or r['signed']==c['signed']),reverse=True)
took=set()
for sc,i,j in pairs:
    r=by[2021][i]; k=key(P21[j]['loan_id'],P21[j]['partner'])
    if r['loan_id'] or k in took or sc<1.4: continue
    r['loan_id']=P21[j]['loan_id']; took.add(k); n+=1
for r in by[2021]:
    if not r['loan_id']:
        print('ID21?',r['title'],r['signed'],r['net'],r['partner'],[(c['year'],c['loan_id'],c['title'][:50],c['signed'],c['net']) for c in P21 if sim(r['title'],c['title'])>.75])
print('2021 re-ID',n)
TFIX={('PH-7058',2009):'Metro Manila Urban Transport Integration Project',('PH-7147',2009):'Kapit-Bisig Laban sa Kahirapan Comprehensive and Integrated Delivery of Social Services Project',
 ('A-200165951',2010):'Credit Line for Solid Waste Management Project',('A-200665109',2010):'Health Sector Reform Project',('A-200565887',2010):'Local Government Units Investment Programme',
 ('France B150A',2010):'Philippine Rural Electrification Service Project',('BMZ-200165960',2010):'Micro, Small and Medium Enterprise Program',
 ('Spain-7',2009):'Solar Power Technology Support to Agrarian Reform Communities (SPOTS) Phase II'}
for (i,y),t in TFIX.items():
    for r in rows:
        if r['loan_id']==i and r['year'] in((2008,y) if y==2009 else (y,)): print('fix',r['year'],r['title']); r['title']=t
for r in rows:
    if r['title'].startswith('Davao City Bypass Construction Project (Southern') and not r['loan_id']: r['loan_id']='PH-P261'
    r['loan_id']=re.sub(r'\s*-\s*(?=\w)','-',r['loan_id'])
    if re.match(r'BMZ-2001659|BMZ-20016596',r['loan_id']): r['loan_id']='BMZ-200165969'; r['title']='SME Financing Program' if r['year']<2010 else r['title']
    if r['title']=='Covid-19 Active Response and': r['title'],r['agency']='Covid-19 Active Response and Expenditure Support Program','DOF'
    if r['title'].endswith('(S'): r['title']='Solar Power Technology Support to Agrarian Reform Communities (SPOTS) Phase II'
    if r['title'].endswith('Natural Disasters Sub-'): r['title']+='Program 3' if '9312' in r['loan_id'] else ''
    r['title']=re.sub(r'(Contract Package \d)\)$',r'\1',re.sub(r'- (?=[A-Z][a-z]+ River)','-',r['title']))
    r['title']=re.sub(r'^(/|\d(?=[A-Z][a-z]|SME))','',r['title']).strip()
    if r['title'].startswith('Value Chain Innovation') and r['year']==2024: r['loan_id'],r['partner']='2000005019 2000005020','IFAD'
for r in rows:
    r['agency']=AGENCY.get(r['agency'],r['agency'])
    r['sector']='ITT' if r['sector']=='IT&T' else r['sector']
    r['key']=key(r['loan_id'],r['partner']) if r['loan_id'] else ''
for y in by:
    c=collections.Counter(r['key'] for r in by[y]); d={k:v for k,v in c.items() if v>1}
    if d: print('DUP',y,d)
G=collections.defaultdict(list)
for r in rows: 
    if r['key']: G[r['key']].append(r)
for k,g in G.items():
    ts=sorted({(q['title'],q['year']) for q in g},key=lambda x:x[1])
    for a,b in zip(ts,ts[1:]):
        if sim(a[0],b[0])<.55: print('DIFF',k,a,b)
    if len({q['partner'] for q in g})>1: print('DP',k,{(q['partner'],q['year']) for q in g})
print(collections.Counter(r['partner'] for r in rows)); print('odd regions',odd); print(len(G))

# ---- output -------------------------------------------------------------
# Loans of one project share a loan ID or a title (financing suffixes ignored).
def ptitle(t):
    t=re.sub(r'\s*\((?![IVX]+\))[A-Z][A-Za-z-]*[A-Z]\)','',t).replace('&','and').replace('Institution Development','Institutional Development')
    t=norm(t); t=re.sub(r'^(philippines?|the) ','',t)
    return re.sub(r'\b(second )?additional financing( for)?\b|\bcomponent \d( program| project)?$|\baiib\b','',t).strip()
up={}
def find(a):
    while up.setdefault(a,a)!=a: a=up[a]
    return a
for r in rows:
    if not r['key']: r['key']='no-id-'+ptitle(r['title']).replace(' ','-')[:50]
    up[find('t:'+ptitle(r['title']))]=find('k:'+r['key'])
groups=collections.defaultdict(list)
for r in rows: groups[find('k:'+r['key'])].append(r)
slugs=set()
for g in groups.values():
    last=max(g,key=lambda r:(r['year'],-len(r['title'])))
    name=re.sub(r'\s*[-(]?\s*(Second )?Additional Financing\)?$','',last['title']).strip()
    s=base=re.sub(r'[^a-z0-9]+','-',name.lower())[:80].strip('-'); n=2
    while s in slugs: s=f'{base}-{n}'; n+=1
    slugs.add(s)
    for r in g: r['project']=s; r['project_name']=name
# A list without an area, sector or loan type takes it from the nearest later list of the same loan.
K=collections.defaultdict(list)
for r in sorted(rows,key=lambda r:r['year']): K[r['key']].append(r)
for g in K.values():
    for f_ in('regions','sector','kind'):
        for r in g:
            if not r[f_]:
                c=sorted((q for q in g if q[f_] and not q.get('_'+f_)),key=lambda q:(q['year']<r['year'],abs(q['year']-r['year'])))
                if c: r['_'+f_]=1; r[f_]=c[0][f_]
rows.sort(key=lambda r:(r['year'],-(r['net'] or 0)))
desc={}
for r in rows:
    if r['desc']: desc[r['project']+'|'+r['key']]=r['desc']   # latest list wins
for r in rows:
    if r['year']==2014: r['net']=None
F_=['year','loan_id','key','title','project','partner','agency','kind','status','regions','sector','signed','effective','closing','revised_closing','net','availed']
(OUT/'aggregates').mkdir(parents=True,exist_ok=True)
counts=collections.Counter(r['year'] for r in rows)
def dump(path,meta,data): path.write_text(json.dumps(dict(metadata=meta,data=data),ensure_ascii=False,separators=(',',':'))+'\n')
dump(OUT/'loans.json',dict(source='DEPDev (formerly NEDA) ODA Portfolio Review annexes',currency='USD',unit='millions',fields=F_,total_count=len(rows)),[[r[f] for f in F_] for r in rows])
dump(OUT/'descriptions.json',dict(source='DEPDev ODA Portfolio Review annexes, CY 2022 to CY 2025',key='project|loan key'),desc)
# Portfolio count and net commitment (USD millions) as stated in each report.
REPORT={2001:(202,13200),2002:(204,11900),2003:(189,10900),2004:(177,10700),2005:(162,10200),2006:(141,9506.27),2007:(130,9746.49),2008:(119,10036.89),2009:(106,9637.21),
 2010:(93,10062.76),2011:(80,8600),2012:(80,8821),2013:(77,9089.02),2014:(76,11181.54),2015:(73,12660),2016:(66,12210),2017:(70,12300),2018:(76,14460),2019:(84,19980),2020:(106,29000),
 2021:(107,30150),2022:(106,30202.54),2023:(113,35070),2024:(111,37220),2025:(112,39710)}
dump(OUT/'aggregates/yearly_totals.json',dict(source='DEPDev ODA Portfolio Reviews, CY 2001 to CY 2025',currency='USD',unit='millions',note='count and net are the totals stated in the report; listed is the number of loans in its published list'),
     [dict(year=y,count=c,net=n,listed=counts.get(y,0)) for y,(c,n) in REPORT.items()])
for y,(c,n) in REPORT.items():
    if y in counts:
        t=sum(r['net'] or 0 for r in rows if r['year']==y)
        flag='' if y==2014 or (counts[y]==c and abs(t-n)<max(1,n*.0006)) else '  <-- differs'
        print(y,counts[y],c,round(t,2),n,flag)
print('loans',len(K),'projects',len(groups)); print(sorted(((len({r['key'] for r in g}),g[0]['project']) for g in groups.values()),reverse=True)[:25])
