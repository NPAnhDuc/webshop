"""Keep the local demo and its temporary Cloudflare/Render bridge connected.

Credentials come only from the parent process environment and are never persisted.
This does not train models, change app code, or provision paid services.
"""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import time
from urllib.parse import urlparse

import requests

TRANSITIONAL = {'created','build_in_progress','pre_deploy_in_progress','update_in_progress'}


class RetryLater(RuntimeError):
    pass


def tunnel_url(text):
    found=re.search(r'https://[a-z0-9-]+\.trycloudflare\.com\b',text)
    return found[0] if found else None


def child_environment(environment, internal_key=None):
    result=dict(environment)
    for key in ('RENDER_API_KEY','KAGGLE_API_TOKEN','AI_INTERNAL_KEY','TUNNEL_TOKEN','TUNNEL_TOKEN_FILE'):
        result.pop(key,None)
    if internal_key:result['AI_INTERNAL_KEY']=internal_key
    result['PYTHON_DOTENV_DISABLED']='1'
    return result


def fatal_tunnel_log(text):
    return 'Unauthorized: Tunnel not found' in text


def live_commit(deployments):
    if not deployments:raise RetryLater('No deployment found')
    if deployments[0]['deploy']['status'] in TRANSITIONAL:raise RetryLater('Another deployment is running')
    for row in deployments:
        d=row['deploy']
        if d.get('status')=='live' and d.get('commit',{}).get('id'):return d['commit']['id']
    raise RetryLater('No live Git commit found')


class RenderClient:
    def __init__(self,key,service_id,session=None,sleep=time.sleep):
        self.session=session or requests.Session()
        self.session.headers.update({'Authorization':'Bearer '+key})
        self.base='https://api.render.com/v1/services/'+service_id
        self.sleep=sleep

    def request(self,method,path,**kwargs):
        response=self.session.request(method,self.base+path,timeout=30,**kwargs)
        if not response.ok:raise RuntimeError('Render HTTP '+str(response.status_code))
        return response

    def configure(self,url,internal_key):
        # Read only deployment metadata; never read existing environment secrets.
        commit=live_commit(self.request('GET','/deploys?limit=20').json())
        for name,value in [('AI_SERVICE_URL',url),('AI_INTERNAL_KEY',internal_key)]:
            self.request('PUT','/env-vars/'+name,json={'value':value})
        deploy=self.request('POST','/deploys',json={'commitId':commit,'clearCache':'do_not_clear'}).json()
        for _ in range(90):
            state=self.request('GET','/deploys/'+deploy['id']).json()
            if state['status']=='live':return {'deploy_id':deploy['id'],'commit':commit}
            if 'failed' in state['status'] or state['status']=='canceled':raise RuntimeError('Render deployment failed')
            self.sleep(5)
        raise RetryLater('Render deployment pending')


def public_health(url):
    """Avoid a cached NXDOMAIN immediately after a quick tunnel is created.

    curl --resolve keeps normal TLS hostname verification, unlike verify=False.
    """
    host=urlparse(url).hostname or ''
    if not re.fullmatch(r'[a-z0-9-]+\.trycloudflare\.com',host):return False
    try:
        answer=requests.get('https://dns.google/resolve',params={'name':host,'type':'A'},timeout=(3,8)).json()
        for row in answer.get('Answer',[]):
            if row.get('type')!=1:continue
            address=str(ipaddress.IPv4Address(row['data']))
            result=subprocess.run(['curl.exe','--silent','--show-error','--max-time','12',
                                   '--connect-timeout','5','--resolve',f'{host}:443:{address}',url+'/health'],
                                  capture_output=True,timeout=15,creationflags=0x08000000 if os.name=='nt' else 0)
            if result.returncode==0:
                data=json.loads(result.stdout)
                if data.get('status')=='healthy' and data.get('engineLoaded'):return True
    except (requests.RequestException,ValueError,OSError,subprocess.TimeoutExpired):
        pass
    return False


class Supervisor:
    def __init__(self,root,renderer,backend,poll=60):
        self.root=Path(root).resolve();self.renderer=renderer;self.backend=backend.rstrip('/');self.poll=poll
        self.runtime=self.root/'runtime/demo-supervisor';self.runtime.mkdir(parents=True,exist_ok=True)
        self.api=None;self.cf=None;self.url=None;self.internal_key=None;self.cf_log=None;self.handles=[]
        self.pending=False;self.public_ready=False;self.remote_failures=0;self.last_warm=0;self.state={'supervisor_pid':os.getpid()}

    def save(self,phase,**fields):
        if phase!='online':fields['online']=False
        self.state.update(phase=phase,updated_at=time.time(),**fields)
        # Only explicit non-credential state is ever serialized.
        temporary=self.runtime/'state.tmp'
        temporary.write_text(json.dumps(self.state,ensure_ascii=False,indent=2),encoding='utf-8')
        temporary.replace(self.runtime/'state.json')
        print(json.dumps({'event':phase,**fields}),flush=True)

    def spawn(self,args,env,name):
        out=open(self.runtime/(name+'.out.log'),'ab');err=open(self.runtime/(name+'.err.log'),'ab')
        self.handles.extend([out,err])
        return subprocess.Popen(args,cwd=self.root,env=env,stdout=out,stderr=err,
                                creationflags=0x08000000 if os.name=='nt' else 0)

    def stop(self,process):
        if process is None or process.poll() is not None:return
        if os.name=='nt':
            subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,timeout=20,
                           creationflags=0x08000000)
        else:process.terminate()

    def api_ready(self):
        if not self.internal_key:return False
        try:
            data=requests.get('http://127.0.0.1:18019/health',timeout=(2,5)).json()
            auth=requests.post('http://127.0.0.1:18019/api/chat/customer',json={'message':''},
                               headers={'X-Internal-Key':self.internal_key},timeout=(2,5))
            return data.get('status')=='healthy' and auth.status_code==400
        except (requests.RequestException,ValueError):return False

    def warm_model(self):
        response=requests.post('http://127.0.0.1:11435/api/chat',json={
            'model':'qwen3:4b-instruct-2507-q4_K_M','stream':False,'think':False,'keep_alive':'15m',
            'messages':[{'role':'user','content':'Reply only: ready'}],
            'options':{'num_predict':8,'num_ctx':6144,'num_gpu':99,'temperature':0}},timeout=(3,120))
        response.raise_for_status()
        if not response.json().get('message',{}).get('content'):raise RuntimeError('Model warm-up failed')
        self.last_warm=time.monotonic()

    def start_api(self):
        self.stop(self.api)
        self.internal_key=secrets.token_hex(32)
        self.pending=True
        self.api=self.spawn(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                             str(self.root/'start-api.ps1'),'-Port','18019','-EmbeddingPort','18011'],
                            child_environment(os.environ,self.internal_key),'api')
        self.save('api_starting',api_launcher_pid=self.api.pid)
        for _ in range(180):
            if self.api.poll() is not None:raise RuntimeError('API launcher exited')
            if self.api_ready():
                self.warm_model();self.pending=True;return
            time.sleep(2)
        raise RetryLater('API startup pending')

    def rotate_tunnel(self):
        self.stop(self.cf)
        self.public_ready=False;self.url=None
        name='tunnel-'+str(time.time_ns())
        self.cf_log=self.runtime/(name+'.err.log')
        self.cf=self.spawn([r'C:\Program Files (x86)\cloudflared\cloudflared.exe','tunnel','--url',
                            'http://127.0.0.1:18019','--no-autoupdate','--protocol','http2'],
                           child_environment(os.environ),name)
        self.save('tunnel_starting',cloudflared_pid=self.cf.pid)
        for _ in range(90):
            if self.cf.poll() is not None:raise RuntimeError('Tunnel launcher exited')
            text=self.cf_log.read_text(encoding='utf-8',errors='replace') if self.cf_log.exists() else ''
            url=tunnel_url(text)
            if url:
                self.url=url
                for _ in range(60):
                    if public_health(url):
                        self.public_ready=True;self.pending=True;self.remote_failures=0;self.save('tunnel_ready',tunnel_url=url);return
                    time.sleep(3)
                raise RetryLater('Public tunnel pending')
            time.sleep(1)
        self.stop(self.cf)
        raise RetryLater('Tunnel URL pending')

    def tunnel_dead(self):
        if self.cf is None or self.cf.poll() is not None:return True
        if self.cf_log and self.cf_log.exists():
            with self.cf_log.open('rb') as handle:
                handle.seek(max(0,self.cf_log.stat().st_size-16000))
                if fatal_tunnel_log(handle.read().decode('utf-8',errors='replace')):return True
        return self.remote_failures>=3

    def step(self):
        if self.api is None or self.api.poll() is not None or not self.api_ready():self.start_api()
        if self.tunnel_dead():self.rotate_tunnel()
        if not self.public_ready:
            if not self.url or not public_health(self.url):raise RetryLater('Public tunnel pending')
            self.public_ready=True;self.pending=True
        if self.pending:
            self.save('render_sync_pending',tunnel_url=self.url)
            deployed=self.renderer.configure(self.url,self.internal_key)
            self.pending=False;self.save('render_synced',**deployed)
        online=False
        try:
            data=requests.get(self.backend+'/api/ai/status',timeout=(3,15)).json()
            online=data.get('online') is True and data.get('url')==self.url
        except (requests.RequestException,ValueError):pass
        self.remote_failures=0 if online else self.remote_failures+1
        self.save('online' if online else 'remote_check_failed',online=online,consecutive_failures=self.remote_failures)
        if time.monotonic()-self.last_warm>=300:self.warm_model()

    def run(self):
        # A process lock prevents two supervisors rotating the same service.
        lock=open(self.runtime/'supervisor.lock','a+b');lock.seek(0);lock.write(b'1');lock.flush();lock.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        try:
            while True:
                try:self.step()
                except Exception as exc:
                    self.save('retry_pending',online=False,error_type=type(exc).__name__)
                time.sleep(self.poll)
        finally:
            self.stop(self.cf);self.stop(self.api);lock.close()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--backend',default='https://webshop-cwnn.onrender.com')
    parser.add_argument('--service-id',default='srv-dbc3eim1egvs739c89h0')
    parser.add_argument('--poll',type=int,default=60)
    args=parser.parse_args()
    if not re.fullmatch(r'srv-[a-z0-9]+',args.service_id):parser.error('Invalid service ID')
    if not args.backend.startswith('https://'):parser.error('Backend must use HTTPS')
    if args.poll<30:parser.error('Polling interval must be at least 30 seconds')
    key=os.environ.get('RENDER_API_KEY')
    if not key:parser.error('RENDER_API_KEY must be provided in the process environment')
    if not (args.root/'start-api.ps1').is_file():parser.error('Local API launcher is missing')
    Supervisor(args.root,RenderClient(key,args.service_id),args.backend,args.poll).run()


if __name__=='__main__':main()
