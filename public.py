"""Public research papers for local, private cross-checking only."""
from pathlib import Path
import os,sys,datetime,hashlib,json,subprocess
D=Path(__file__).absolute().parent
Papers=["https://cris.unibo.it/retrieve/handle/11585/898331/9320cbbb-22b6-4d6f-b879-07a3173b2d76/Postprint%20Dongellini_ATE%202022.pdf","https://pdfs.semanticscholar.org/2695/a2dfb9a263406eacecf45f2d9f178585b5d0.pdf"]
def public(i):
    name=('bologna','metals')[i]
    q=D/(name+'.pdf')
    if q.exists():raise ValueError('exists')
    url=Papers[i]
    proc=subprocess.run(['/usr/bin/curl','-q','--proto','=https','--proto-redir','=https','-sf','--connect-timeout','12','--max-time','48','--max-filesize','14000000','--max-redirs','0','-w','\n%{http_code}',url],capture_output=True,timeout=59)
    if proc.returncode or not proc.stdout.endswith(b'\n200')or proc.stdout[:5]!=b'%PDF-':
        print(name,proc.returncode,proc.stdout[-3:]if proc.stdout[-3:].isdigit()else False);return
    a=proc.stdout[:-4]
    assert len(a)<14000000 and b'%%EOF' in a[-5000:] and q.resolve()==q
    with q.open('xb')as h:h.write(a)
    v=dict(checked=datetime.datetime.now().astimezone().isoformat(timespec='seconds'),source=url,length=len(a),
       sha256=hashlib.sha256(a).hexdigest(),shared=False)
    with q.with_suffix('.json').open('x')as h:json.dump(v,h,indent=1);h.write('\n')
    print(name,len(a),v['sha256'])
if __name__=='__main__':
    os.umask(0o077)
    for a in sys.argv[1:]:public(int(a))
