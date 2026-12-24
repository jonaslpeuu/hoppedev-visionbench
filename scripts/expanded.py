import base64, concurrent.futures as cf, hashlib, html, io, json, math, os, re, statistics, time, unicodedata, urllib.request, urllib.parse, urllib.error
from pathlib import Path
from PIL import Image, ImageOps

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results'/'expanded'; OUT.mkdir(parents=True,exist_ok=True)
DATA=ROOT/'dataset'; (DATA/'images').mkdir(exist_ok=True)
UA='HoppeDevVisionBench/1.0 (research@hoppedev.app; CC0 pilot)'
API='https://openrouter.ai/api/v1'
CAP=.45; MAX_MODELS=40; MAX_OUTPUT=256; CONCURRENCY=8
PROMPT=(ROOT/'prompt.txt').read_text(encoding='utf-8').strip()
PROMPT_SHA=hashlib.sha256(PROMPT.encode()).hexdigest()
KEY=os.environ.get('OPENROUTER_API_KEY','')
def save(p,obj): p.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def request(url,body=None,auth=False,timeout=18):
    headers={'User-Agent':UA,'Accept':'application/json'}
    if auth: headers['Authorization']='Bearer '+KEY
    if body is not None: headers['Content-Type']='application/json'
    req=urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,headers=headers)
    with urllib.request.urlopen(req,timeout=timeout) as response:
        return json.load(response)
def check_key():
    if not KEY: raise RuntimeError('Missing OPENROUTER_API_KEY')
    d=request(API+'/key',auth=True)['data']
    if not isinstance(d.get('limit'),(int,float)) or not 0<d['limit']<=.50:raise RuntimeError('Refusing to run: API key must have a positive total limit of $0.50 or less')
    if not isinstance(d.get('limit_remaining'),(int,float)) or d['limit_remaining']<=0:raise RuntimeError('No verified remaining credit')
    return min(CAP,float(d['limit_remaining'])-.01)
def clean_html(s):return html.unescape(re.sub(r'<[^>]+>','',s or '')).strip()
def dataset():
    source=json.loads((DATA/'sources.json').read_text())
    titles=['File:'+x['file'] for x in source]
    query=urllib.parse.urlencode({'action':'query','format':'json','formatversion':'2','prop':'imageinfo','iiprop':'url|extmetadata|sha1','titles':'|'.join(titles),'iiurlwidth':'640'})
    pages=request('https://commons.wikimedia.org/w/api.php?'+query,timeout=40)['query']['pages']
    lookup={p['title'].casefold():p for p in pages}
    def fetch_item(x):
        p=lookup['File:'.casefold()+x['file'].casefold()]
        info=p['imageinfo'][0];md=info['extmetadata']
        license_name=md.get('LicenseShortName',{}).get('value','')
        license_url=md.get('LicenseUrl',{}).get('value','')
        if license_name.casefold() not in ('cc0','cc0 1.0') or 'creativecommons.org/publicdomain/zero/1.0' not in license_url:raise ValueError('CC0 metadata not confirmed for '+x['id'])
        def valid_url(value):
            if not isinstance(value,str):return None
            value=urllib.parse.urljoin('https://commons.wikimedia.org/',value)
            parsed=urllib.parse.urlparse(value)
            if parsed.scheme=='https' and parsed.hostname and (parsed.hostname=='wikimedia.org' or parsed.hostname.endswith('.wikimedia.org')):return value
            return None
        url=valid_url(info.get('thumburl')) or valid_url(info.get('url'))
        if not url:raise ValueError('Unexpected image hosts: '+str([urllib.parse.urlparse(str(info.get(k,''))).hostname for k in ('thumburl','url')]))
        req=urllib.request.Request(url,headers={'User-Agent':UA,'Accept':'image/*'})
        with urllib.request.urlopen(req,timeout=25) as resp:
            if not valid_url(resp.url):raise ValueError('Unexpected image redirect host: '+str(urllib.parse.urlparse(resp.url).hostname))
            raw=resp.read(12*1024*1024+1)
        if len(raw)>12*1024*1024:raise ValueError('Image too large')
        img=ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert('RGB');img.thumbnail((384,384),Image.Resampling.LANCZOS)
        dest=DATA/'images'/(x['id']+'.jpg');img.save(dest,format='JPEG',quality=86,optimize=True)
        b=dest.read_bytes()
        return dict(x,source=info.get('descriptionurl',x['source']),sourceImageUrl=info['url'],sourceSha1=info.get('sha1'),licenseVerified=license_name,licenseUrl=license_url,creator=clean_html(md.get('Artist',{}).get('value','')),sha256=hashlib.sha256(b).hexdigest(),image='images/'+dest.name,width=img.width,height=img.height,preprocessing='EXIF orientation, RGB, fit 384x384 without upscaling, JPEG quality 86, strip metadata')
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        images=list(pool.map(fetch_item,source))
    assert len(images)==20 and len({x['sha256'] for x in images})==20
    save(DATA/'manifest.json',images);return images
def norm(s):return ' '.join(re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKC',s).casefold()).split())
def score(raw,item):
    try:
        v=json.loads(raw)
        if not isinstance(v,dict) or set(v)!={'status','label','confidence','evidence'}:return 'invalid',False
        status=v['status'];lab=v['label'];ev=v['evidence'];conf=v['confidence']
        if not isinstance(ev,str) or len(ev)>160 or not isinstance(conf,(int,float)) or isinstance(conf,bool) or not 0<=conf<=1:return 'invalid',False
        if status=='abstain' and lab is None and conf==0:return 'abstain',False
        if status!='identified' or not isinstance(lab,str) or not lab or len(lab)>80:return 'invalid',False
        return 'ok',norm(lab) in {norm(a) for a in item['aliases']}
    except (ValueError,TypeError):return 'invalid',False
def num(p,k):
    v=float(p.get(k,0) or 0)
    if not math.isfinite(v) or v<0:raise ValueError('Invalid price')
    return v
def reserve(p):
    # conservative estimate, not guaranteed provider tokenization bound.
    return (8192*num(p,'prompt')+MAX_OUTPUT*(num(p,'completion')+num(p,'internal_reasoning'))+num(p,'request')+num(p,'image'))*1.2+0.000001
def catalog():
    models=request(API+'/models?input_modalities=text,image&output_modalities=text',auth=True)['data'];c=[]
    for m in models:
        a=m.get('architecture',{});p=m.get('pricing',{})
        if 'image' not in a.get('input_modalities',[]) or 'text' not in a.get('output_modalities',[]) or not m.get('id') or m['id'].startswith('openrouter/'):continue
        if not all(k in p for k in ('prompt','completion')):continue
        if 'max_tokens' not in m.get('supported_parameters',[]):continue
        try: estimate=reserve(p)
        except (TypeError,ValueError):continue
        if estimate*20>CAP:continue
        c.append({'id':m['id'],'name':m.get('name',m['id']),'pricing':p,'reservedPerRequest':estimate,'supported_parameters':m.get('supported_parameters',[])})
    c.sort(key=lambda m:(m['reservedPerRequest'],m['id']));save(OUT/'catalog.json',c);return c
def call(m,item):
    raw=None;route=None;reported=None;usage=None;status='error';correct=False;err=None
    start=time.monotonic();p=m['pricing'];img=base64.b64encode((DATA/item['image']).read_bytes()).decode('ascii')
    # max_price prompt/completion are USD per million tokens, image/request USD per unit.
    max_price={'prompt':num(p,'prompt')*1.1e6,'completion':num(p,'completion')*1.1e6,'request':num(p,'request')*1.1,'image':num(p,'image')*1.1}
    body={'model':m['id'],'messages':[{'role':'user','content':[{'type':'text','text':PROMPT},{'type':'image_url','image_url':{'url':'data:image/jpeg;base64,'+img}}]}],'max_tokens':MAX_OUTPUT,'stream':False,'usage':{'include':True},'provider':{'allow_fallbacks':True,'require_parameters':True,'sort':'price','max_price':max_price}}
    if 'temperature' in m['supported_parameters']:body['temperature']=0
    if 'reasoning' in m['supported_parameters']:body['reasoning']={'enabled':False}
    try:
        obj=request(API+'/chat/completions',body,auth=True,timeout=20);usage=obj.get('usage') or {};route=obj.get('provider')
        x=usage.get('cost');reported=float(x) if isinstance(x,(int,float)) and math.isfinite(x) and x>=0 else None
        raw=obj['choices'][0]['message']['content'];status,correct=score(raw,item)
    except urllib.error.HTTPError as e:err='HTTP '+str(e.code);status='error'
    except TimeoutError:err='timeout';status='timeout'
    except Exception as e:err=type(e).__name__
    return {'modelId':m['id'],'model':m['name'],'imageId':item['id'],'imageSha256':item['sha256'],'promptSha256':PROMPT_SHA,'track':'openrouter','route':route,'status':status,'correct':correct,'rawResponse':raw if isinstance(raw,str) else None,'latencyMs':round((time.monotonic()-start)*1000),'costUsd':reported,'usage':usage,'error':err,'pricingSource':'https://openrouter.ai/models/'+m['id'],'pricing':p,'maxOutputTokens':MAX_OUTPUT,'attempt':1}
def wilson(k,n):
    z=1.96;p=k/n;d=1+z*z/n;c=(p+z*z/2/n)/d;h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0,c-h),min(1,c+h)]
def summarize(m,rows):
    n=len(rows);k=sum(x['correct'] for x in rows);valid=[x['latencyMs'] for x in rows if x['status'] in ('ok','abstain','invalid')];valid.sort()
    has_cost=all(x['costUsd'] is not None for x in rows)
    return {'model':m['name'],'modelId':m['id'],'provider':'OpenRouter / '+m['id'].split('/')[0],'track':'openrouter','status':'complete' if n==20 else 'partial','n':n,'accuracy':k/n,'accuracyCI95':wilson(k,n),'correct':k,'costUsdPer1000':sum(x['costUsd'] for x in rows)*1000/n if has_cost else None,'medianLatencyMs':statistics.median(valid) if valid else None,'p95LatencyMs':valid[math.ceil(.95*len(valid))-1] if valid else None,'failureRate':sum(x['status'] in ('error','timeout','invalid') for x in rows)/n,'coverage':sum(x['status']=='ok' for x in rows)/n,'routes':sorted({x['route'] for x in rows if x['route']})}

def expanded_catalog():
    models=request(API+'/models?input_modalities=text,image&output_modalities=text',auth=True)['data']
    free=[]; paid=[]; skipped=[]
    for m in models:
        a=m.get('architecture',{});p=m.get('pricing',{});mid=m.get('id','')
        if not mid or 'image' not in a.get('input_modalities',[]) or 'text' not in a.get('output_modalities',[]):continue
        try:
            if not all(k in p for k in ('prompt','completion')):raise ValueError('missing prices')
            estimate=reserve(p)*1.1
            is_free=all(num(p,k)==0 for k in ('prompt','completion','image','request','internal_reasoning'))
        except (ValueError,TypeError):
            skipped.append({'id':mid,'reason':'unverified pricing'});continue
        if 'max_tokens' not in m.get('supported_parameters',[]):
            skipped.append({'id':mid,'free':is_free,'reason':'catalog does not declare output cap support'});continue
        candidate={'id':mid,'name':m.get('name',mid),'pricing':p,'reservedPerRequest':estimate,'supported_parameters':m.get('supported_parameters',[]),'free':is_free}
        if is_free:free.append(candidate)
        elif not mid.startswith('openrouter/'):paid.append(candidate)
    # Interleave provider families and low/mid/high price tiers; do not silently repeat prior complete results.
    prior=json.loads((ROOT/'results/pilot.json').read_text())['results']
    complete={x['modelId'] for x in prior if x['failureRate']==0}
    paid=[m for m in paid if m['id'] not in complete]
    families={}
    for m in paid:families.setdefault(m['id'].split('/')[0],[]).append(m)
    preferred=['openai','anthropic','google','qwen','deepseek','mistralai','x-ai','amazon','meta-llama','nvidia','tencent','z-ai','moonshotai']
    names=sorted(families,key=lambda x:(preferred.index(x) if x in preferred else len(preferred),x))
    for f,group in families.items():
        group.sort(key=lambda m:m['reservedPerRequest'])
        # Cheap and middle-tier models first; then expensive models and remaining distinct IDs.
        indexes=list(dict.fromkeys([0,len(group)//2,len(group)-1]+list(range(len(group)))))
        families[f]=[group[i] for i in indexes]
    order=[]
    while any(families.values()):
        for f in names:
            if families[f]:order.append(families[f].pop(0))
    free.sort(key=lambda x:x['id'])
    save(OUT/'catalog.json',{'free':free,'paid':order,'skipped':skipped,'excludedPriorZeroFailure':sorted(complete)})
    return free,order
def main():
    allowance=check_key()
    if allowance<=0:raise RuntimeError('Insufficient verified budget')
    images=json.loads((DATA/'manifest.json').read_text())
    assert len(images)==20 and all(hashlib.sha256((DATA/x['image']).read_bytes()).hexdigest()==x['sha256'] for x in images)
    free,paid=expanded_catalog(); models=free+paid[:60]; rows={m['id']:[] for m in models}
    charged=held=0.;start=time.monotonic();records=OUT/'records.jsonl';records.write_text('')
    def publish():
        out=[]
        for m in models:
            if rows[m['id']]:
                x=summarize(m,rows[m['id']]);x['freeCatalog']=m['free'];out.append(x)
        save(OUT/'summary.json',{'status':'pilot','protocolVersion':'openrouter-expanded-1','datasetVersion':'cc0-20-pilot','promptSha256':PROMPT_SHA,'routing':'price sorted, provider fallback enabled, capped prices, output limited to 256','requestCount':sum(len(v) for v in rows.values()),'freeCatalogCount':len(free),'freeAttempted':sum(bool(rows[m['id']]) for m in free),'modelCount':len(out),'reportedSpendUsd':charged,'unreportedCostReserveUsd':held,'budgetUsd':allowance,'results':out})
    def wave(pool,tasks):
        nonlocal charged,held
        pending=[];reserved=0.
        for m,img in tasks:
            est=m['reservedPerRequest']
            if charged+held+reserved+est>allowance:continue
            if time.monotonic()-start>390:break
            reserved+=est;pending.append((m,pool.submit(call,m,img)))
        with records.open('a',encoding='utf-8') as out:
            for m,f in pending:
                r=f.result();r['protocolVersion']='openrouter-expanded-1';r['freeCatalog']=m['free']
                rows[m['id']].append(r);out.write(json.dumps(r,ensure_ascii=False)+'\n')
                if r['costUsd'] is None:held+=m['reservedPerRequest']
                else:charged+=r['costUsd']
        publish()
        return len(pending)
    with cf.ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        # Probe every eligible free endpoint, including those that were unavailable in the first run.
        for i in range(0,len(free),CONCURRENCY):
            wave(pool,[(m,images[0]) for m in free[i:i+CONCURRENCY]])
        # Complete free sets first, then diverse paid model batches in parallel waves.
        active=[m for m in free if rows[m['id']] and rows[m['id']][0]['status'] not in ('error','timeout')]
        for m in active:
            for i in range(1,len(images),CONCURRENCY):
                if not wave(pool,[(m,x) for x in images[i:i+CONCURRENCY]]):break
        for i in range(0,len(paid[:60]),CONCURRENCY):
            group=paid[i:i+CONCURRENCY]
            if not wave(pool,[(m,images[0]) for m in group]):break
            for m in group:
                if not rows[m['id']] or rows[m['id']][0]['status'] in ('error','timeout'):continue
                for j in range(1,len(images),CONCURRENCY):
                    if not wave(pool,[(m,x) for x in images[j:j+CONCURRENCY]]):break
            if time.monotonic()-start>390 or charged+held>=allowance:break
    publish()
    print('Expanded run: attempted models',sum(bool(v) for v in rows.values()),'requests',sum(len(v) for v in rows.values()),'reported spend',charged,'reserved unknown',held,flush=True)
if __name__=='__main__':main()
