#!/usr/bin/env python3
"""Docker regression for the public MCP boundary; generates disposable state only."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[1]
project = 'aob-isolation-' + uuid.uuid4().hex[:10]
env = dict(os.environ, AOB_DB_PASSWORD=secrets.token_urlsafe(24),
           AOB_DB_ADMIN_PASSWORD=secrets.token_urlsafe(24))
compose = ['docker', 'compose', '-p', project, '-f', str(ROOT / 'runtime/isolation/compose.yaml')]


def run(args, *, source=None):
    return subprocess.check_output(args, input=source, text=True, env=env)


def execute(service, source, user=None):
    args = compose + ['exec', '-T']
    if user:
        args += ['--user', user]
    return run(args + [service, 'python', '-'], source=source)


try:
    config = json.loads(run(compose + ['config', '--format', 'json']))
    services = config['services']
    assert set(services['main']['networks']) == {'agent'}
    assert set(services['couchdb']['networks']) == {'database'}
    assert set(services['wo-mcp']['networks']) == {'agent', 'database'}
    for service in services.values():
        assert not service.get('ports') and not service.get('privileged')
        assert service.get('network_mode') != 'host'
    assert not services['main'].get('environment')
    assert services['main']['user'] == '1001:1001'
    assert services['main']['cap_drop'] == ['ALL']
    assert not services['main'].get('cap_add')
    assert [v['source'] for v in services['main']['volumes']] == ['exchange']
    assert all(n['internal'] for n in config['networks'].values())
    print(run(compose + ['up', '-d', '--wait', '--wait-timeout', '120']), flush=True)
    # Reinitializing an already-owned exchange volume must also be safe.
    run(compose + ['run', '--rm', '--no-deps', 'workspace-init'])
    # Trusted bootstrap only: no seed files, host caches, or benchmark data.
    bootstrap = '''import os,requests
from pathlib import Path
admin = ADMIN_PASSWORD
session=requests.Session();session.auth=('admin',admin)
base='http://couchdb:5984'
for db in ('_users','_replicator','_global_changes','workorder','failure_code'):
 r=session.put(base+'/'+db);assert r.status_code in (201,202,412),r.status_code
r=session.put(base+'/_users/org.couchdb.user:runtime',json={'name':'runtime','password':os.environ['COUCHDB_PASSWORD'],'roles':['runtime'],'type':'user'});r.raise_for_status()
for db in ('workorder','failure_code'):
 r=session.put(base+'/'+db+'/_security',json={'admins':{'names':['admin'],'roles':[]},'members':{'names':['runtime'],'roles':[]}});r.raise_for_status()
'''.replace('ADMIN_PASSWORD', repr(env['AOB_DB_ADMIN_PASSWORD']))
    execute('wo-mcp', bootstrap)
    db_id = run(compose + ['ps', '-q', 'couchdb']).strip()
    info = json.loads(run(['docker', 'inspect', db_id]))[0]
    assert not info['HostConfig'].get('PortBindings')
    addresses = [v['IPAddress'] for v in info['NetworkSettings']['Networks'].values()]
    probe = '''import asyncio,json,os,socket
from pathlib import Path
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
assert not any('COUCHDB' in k or k.startswith('AOB_DB_') for k in os.environ)
assert not Path('/var/run/docker.sock').exists()
for host in HOSTS:
 try:
  with socket.create_connection((host,5984),timeout=2): pass
 except OSError: continue
 raise AssertionError('Agent reached CouchDB: '+host)
async def main():
 async with streamablehttp_client('http://wo-mcp:8000/mcp') as (reader,writer,_):
  async with ClientSession(reader,writer) as session:
   await session.initialize()
   async def call(name,args):
    result=await session.call_tool(name,args)
    assert not result.isError,result
    value=result.structuredContent
    if value is None: value=json.loads(result.content[0].text)
    if isinstance(value,dict) and set(value)=={'result'}: value=value['result']
    assert isinstance(value,dict) and not value.get('error'),value
    return value
   await call('generate_work_order',{'wonum':'BOUNDARY-CHECK','site_id':'TEST','asset_num':'TEST','description':'Disposable runtime check'})
   result=await call('get_workorder',{'wonum':'BOUNDARY-CHECK','site_id':'TEST'})
   assert result['work_order']['description']=='Disposable runtime check',result
   Path('/workspace-share/agent-output').write_text('agent-to-server')
   assert Path('/workspace-share/server-output').read_text()=='server-to-agent'
asyncio.run(main())
print('PASS: agent Python blocked by hostname and IP; MCP write/read and server-to-agent files work')
'''.replace('HOSTS', repr(['couchdb', '127.0.0.1', 'host.docker.internal'] + addresses))
    execute('wo-mcp', "from pathlib import Path; Path('/workspace-share/server-output').write_text('server-to-agent')")
    print(execute('main', probe), flush=True)
    print(execute('wo-mcp', '''import os,requests
from pathlib import Path
assert Path('/workspace-share/agent-output').read_text()=='agent-to-server'
r=requests.get('http://couchdb:5984/workorder/_all_docs',params={'include_docs':'true'},auth=('runtime',os.environ['COUCHDB_PASSWORD']));r.raise_for_status()
assert any(x.get('doc',{}).get('wonum')=='BOUNDARY-CHECK' for x in r.json()['rows'])
print('PASS: persisted write independently verified; agent-to-server file works')
'''), flush=True)
finally:
    subprocess.run(compose + ['down', '-v', '--remove-orphans'], env=env, check=True)
