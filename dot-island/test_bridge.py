import copy
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import unittest

import bridge as b

BASE={'updatedAt':'2026-01-01T10:00:00+00:00','project':'Пример','maxActive':6,
      'coordinator':{'status':'working','task':'Проверяет итог'},
      'agents':[{'slot':1,'label':'Один','role':'Проверка','status':'working','task':'Сверяет итог'}],
      'events':[{'time':'2026-01-01T08:00:00Z','text':'Начата проверка'}]}

class BridgeTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root=Path(t.name); self.d=self.root/'data'; b.private_dir(self.d)
        self.source=self.root/'input.json'; self.web=self.root/'web'; self.web.mkdir()
        (self.web/'index.html').write_text('<!doctype html><title>Island</title>'); (self.web/'app.js').write_text('"use strict";')
    def write(self,o):
        self.source.write_bytes(b.pack(o)); b.publish(self.d,str(self.source))
    def http(self):
        s=b.ThreadingHTTPServer(('127.0.0.1',0),b.handler(self.d,self.web)); self.addCleanup(s.server_close)
        t=threading.Thread(target=s.serve_forever,kwargs={'poll_interval':.02},daemon=True); t.start(); self.addCleanup(t.join); self.addCleanup(s.shutdown)
        def request(path,method='GET',headers=None):
            c=http.client.HTTPConnection('127.0.0.1',s.server_port,timeout=2)
            c.request(method,path,headers=headers or {}); r=c.getresponse(); result=(r.status,r.read(),dict(r.getheaders())); c.close(); return result
        return request
    def test_valid_timestamp_conversion_and_limits(self):
        x=copy.deepcopy(BASE); x['agents'][0]['task']='обычный текст '*100; x['updatedAt']='2026-01-01T12:00:00+02:00'
        s=b.snapshot(x); self.assertEqual(s['updatedAt'],'2026-01-01T10:00:00Z'); self.assertLessEqual(len(s['agents'][0]['task']),180)
    def test_schema_limits(self):
        for key,value in [('agents',[BASE['agents'][0]]*7),('agents',[BASE['agents'][0]]*2),('maxActive',True),('maxActive',7),('maxActive',0),('agents',[dict(BASE['agents'][0],slot=True)]),('agents',[dict(BASE['agents'][0],slot=7)]),('agents',[dict(BASE['agents'][0],status='invented')]),('updatedAt','2026-01-01T12:00:00'),('events',[BASE['events'][0]]*65),('project','test@example.org')]:
            with self.subTest(key=key),self.assertRaises(ValueError): b.snapshot(dict(BASE,**{key:value}))
        six=[dict(BASE['agents'][0],slot=i+1) for i in range(6)]
        self.assertEqual(len(b.snapshot(dict(BASE,agents=six))['agents']),6)
        with self.assertRaises(ValueError): b.snapshot(dict(BASE,maxActive=5,agents=six))
        with self.assertRaises(ValueError): b.snapshot(dict(BASE,internal='x'))
        with self.assertRaises(ValueError): b.decode(b'{"a":1,"a":2}')
        with self.assertRaises(ValueError): b.decode(b' '*65537)
    def test_atomic_no_damage_and_offline_publish(self):
        self.write(BASE); original=(self.d/'state.json').read_bytes()
        with self.assertRaises(ValueError): self.write(dict(BASE,updatedAt='2025-12-28T15:55:52Z'))
        with self.assertRaises(ValueError): self.write(dict(BASE,agents=[{'slot':0}]))
        self.assertEqual((self.d/'state.json').read_bytes(),original); self.assertEqual((self.d/'state.json').stat().st_mode&0o777,0o600)
        self.assertFalse(b.running(self.d)); req=self.http(); self.assertEqual(json.loads(req('/state.json')[1]),b.snapshot(BASE))
    def test_concurrent_reads_are_complete(self):
        self.write(BASE); seen=[]; errors=[]; stop=threading.Event(); ready=threading.Event()
        def read():
            while not stop.is_set():
                try: seen.append(b.canonical_state(self.d)['project']); ready.set()
                except Exception as exc: errors.append(exc); ready.set(); break
        t=threading.Thread(target=read); t.start(); ready.wait(2)
        try:
            for i in range(12): self.write(dict(BASE,project='Проверка '+str(i)))
        finally: stop.set(); t.join(2)
        self.assertFalse(errors); self.assertTrue(seen); self.assertEqual(b.canonical_state(self.d)['project'],'Проверка 11')
    def test_http_routes_and_boundaries(self):
        req=self.http(); self.assertEqual(req('/state.json')[0],404); self.assertEqual(json.loads(req('/health')[1])['ok'],True)
        self.assertEqual(req('/')[0],200); self.assertEqual(req('/app.js')[0],200); self.assertEqual(req('/state.json','POST')[0],501)
        secret=self.root/'private.txt'; secret.write_text('not served'); (self.web/'unlinked.js').symlink_to(secret)
        for route in ('/.island/state.json','/bridge.py','/../private.txt','/unlinked.js','/unused','/file.json'):
            self.assertEqual(req(route)[0],404)
        self.assertEqual(req('/health',headers={'Host':'unrelated.example:7777'})[0],403)
        self.assertEqual(req('/state.json',headers={'Sec-Fetch-Site':'cross-site','Sec-Fetch-Mode':'cors'})[0],403)
        self.write(BASE); code,body,headers=req('/state.json'); self.assertEqual(code,200); self.assertEqual(json.loads(body)['project'],'Пример'); self.assertEqual(headers['Cache-Control'],'no-store'); self.assertNotIn('Access-Control-Allow-Origin',headers)
    def test_cli_start_second_start_stop_and_port_collision(self):
        cmd=[sys.executable,str(Path(b.__file__).resolve()),'--data-dir',str(self.d)]
        def run(*args,raw=None): return subprocess.run(cmd+list(args),input=raw,capture_output=True,timeout=9)
        self.addCleanup(lambda:run('stop'))
        self.assertEqual(run('publish','-',raw=b.pack(BASE)).returncode,0); self.assertNotEqual(run('publish','-',raw=b'nope').returncode,0)
        (self.d/'run.json').write_bytes(b.pack({'nonce':'obsolete','port':1}))
        one=run('start','--port','0'); self.assertEqual(one.returncode,0,one.stderr.decode()); two=run('start','--port','0'); self.assertEqual(one.stdout,two.stdout)
        addr=b.read_record(self.d)['port']; c=http.client.HTTPConnection('127.0.0.1',addr,timeout=2); c.request('GET','/state.json'); self.assertEqual(c.getresponse().read(),b.pack(b.snapshot(BASE))); c.close()
        self.assertEqual(run('stop').returncode,0); self.assertFalse(b.running(self.d)); self.assertEqual(run('stop').returncode,0)
        with socket.socket() as other:
            other.bind(('127.0.0.1',0)); other.listen(1); occupied=other.getsockname()[1]
            self.assertNotEqual(run('start','--port',str(occupied)).returncode,0); self.assertFalse(b.running(self.d)); self.assertGreaterEqual(other.getsockname()[1],1)
if __name__=='__main__': unittest.main()
