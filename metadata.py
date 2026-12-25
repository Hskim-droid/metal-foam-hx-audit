from pathlib import Path
import subprocess,json,os,datetime,hashlib
D=Path(__file__).absolute().parent
URL='https://www.mdpi.com/2075-4701/14/7/750'
def get(url):
    req=subprocess.run(['/usr/bin/curl','-q','-sf','--max-filesize','7000000','--proto','=https','--connect-timeout','10','--max-time','26','-w','\n%{http_code}',url],capture_output=True,timeout=33)
    ok=req.returncode==0 and req.stdout.endswith(b'\n200')
    a=req.stdout[:-4]if ok else b''
    code=req.stdout[-3:];return a,int(code)if code.isdigit()else -1
def digest(b):return hashlib.sha256(b).hexdigest()
def obs():
    results=[]
    for u in ['https://api.crossref.org/works/10.3390/met14070750',URL,URL+'/pdf',URL+'/xml','https://mdpi-res.com/d_attachment/metals/metals-14-00750/article_deploy/metals-14-00750-v2.pdf']:
        a,s=get(u)
        entry=dict(at=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),source=u,code=s,bytes=len(a),sha256=digest(a)if a else None)
        if a and 'crossref.org'in u:
            z=json.loads(a)['message']; assert z['DOI']=='10.3390/met14070750'and 'Air-Cooled Metal Foam'in z['title'][0]
            entry.update(updated_by=len(z.get('updated-by',[])),relations=sorted(z.get('relation',{})),publication=z['published']['date-parts'],title=z['title'][0],license=[i['URL']for i in z.get('license',[])])
        elif a and a[:5]==b'%PDF-':
            entry['matches_local']=digest(a)==digest((D/'metals.pdf').read_bytes())
        elif a:
            entry.update(count17=a.count(b'17.7%'),count20=a.count(b'20.3%'),hasTable=b'1789'in a,correction_label=b'Correction:'in a)
        print(entry,flush=True);results.append(entry)
    p=D/'accessible.json'
    with p.open('x')as f:json.dump(results,f,indent=1);f.write('\n')
if __name__=='__main__':os.umask(0o077);obs()
