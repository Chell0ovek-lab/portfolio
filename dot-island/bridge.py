#!/usr/bin/env python3
"""Локальный мост «Остров Дота». Python >=3.9, только стандартная библиотека."""
import argparse
import datetime as dt
import fcntl
import json
import mimetypes
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import time
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
DEFAULT_DATA = ROOT / '.island'
LIMIT = 65536
STATES = {'working', 'idle', 'completed', 'waiting', 'interrupted'}
ALLOWED = {'.html', '.js', '.css', '.svg', '.png', '.jpg', '.webp', '.ico', '.woff2', '.webmanifest', '.mjs'}
OBVIOUS_SECRETS = re.compile(r'(?i)(?:https?://|[\w.+-]+@[\w.-]+\.[a-z]{2,}|(?:api[_-]?key|password|пароль|bearer|access[_-]?token)\s*[:=]\s*\S|[a-z0-9._-]{32,}|(?:sk-|ghp_|xox[bp]-)[A-Za-z0-9_-]{10,}|-----BEGIN [A-Z ]+-----|(?:/Users/|/home/|[A-Z]:\\Users\\))')


def atom(path, raw):
    fd, name = tempfile.mkstemp(prefix='.next-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(raw); f.flush(); os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name): os.unlink(name)


def pack(o):
    return (json.dumps(o, ensure_ascii=False, separators=(',', ':')) + '\n').encode()


def decode(raw):
    if len(raw) > LIMIT: raise ValueError('Снимок слишком большой (максимум 64 КиБ).')
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs): raise ValueError('Повтор ключа в JSON.')
        return obj
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique)


def obj(x, keys, optional=()):
    if not isinstance(x, dict) or not keys <= set(x) or set(x) - keys - set(optional):
        raise ValueError('Неизвестные или пропущенные поля в снимке.')
    return x


def txt(x, limit, empty=True):
    if not isinstance(x, str): raise ValueError('Ожидался краткий текст.')
    x = ' '.join(''.join(' ' if unicodedata.category(c).startswith('C') else c for c in x).split())
    if OBVIOUS_SECRETS.search(x) or '<' in x or '>' in x: raise ValueError('Подготовьте короткое описание без ссылок, реквизитов, ключей, путей или разметки.')
    if not x and not empty: raise ValueError('Пустое название.')
    return x if len(x) <= limit else x[:limit-1].rstrip() + '…'


def iso(s):
    if not isinstance(s, str) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)', s): raise ValueError('Нужна метка ISO 8601 с часовым поясом.')
    return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(dt.timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')


def status(s, options):
    if not isinstance(s,str) or s not in options: raise ValueError('Неизвестный статус.')
    return s


def snapshot(o):
    obj(o, {'project','updatedAt','agents','coordinator','maxActive','events'})
    if type(o['maxActive']) is not int or not 1 <= o['maxActive'] <= 6: raise ValueError('maxActive должен быть целым числом от 1 до 6.')
    co = obj(o['coordinator'], {'status','task'})
    result = {'updatedAt':iso(o['updatedAt']), 'project':txt(o['project'],100,False), 'maxActive':o['maxActive'], 'coordinator':{'status':status(co['status'],{'working','idle'}),'task':txt(co['task'],180)}, 'agents':[], 'events':[]}
    if not isinstance(o['agents'], list) or len(o['agents']) > 6: raise ValueError('Допустимо шесть слотов.')
    seen = set()
    for a in o['agents']:
        obj(a,{'slot','label','role','status','task'},('startedAt','endedAt'))
        i = a['slot']
        if type(i) is not int or not 1 <= i <= 6 or i in seen: raise ValueError('Слот должен быть уникальным числом 1–6.')
        seen.add(i)
        row = dict(slot=i,label=txt(a['label'],36,False),role=txt(a['role'],60),status=status(a['status'],STATES),task=txt(a['task'],180))
        row.update({k:iso(a[k]) for k in ('startedAt','endedAt') if k in a})
        if 'endedAt' in row and 'startedAt' in row and row['endedAt'] < row['startedAt']: raise ValueError('Конец раньше начала.')
        result['agents'].append(row)
    if sum(row['status']=='working' for row in result['agents'])>result['maxActive']: raise ValueError('Число активных исполнителей превышает указанную вместимость.')
    if not isinstance(o['events'],list) or len(o['events'])>64: raise ValueError('Не более 64 событий.')
    for e in o['events']:
        obj(e,{'time','text'})
        result['events'].append(dict(time=iso(e['time']),text=txt(e['text'],180,False)))
    return result


def private_dir(path):
    path.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077: raise ValueError('Папка состояния должна принадлежать вам и иметь права 0700.')


def canonical_state(data):
    with (data/'state.json').open('rb') as f: return snapshot(decode(f.read(LIMIT+1)))


def publish(data, source):
    if source=='-': raw=sys.stdin.buffer.read(LIMIT+1)
    else:
        with open(source,'rb') as f: raw=f.read(LIMIT+1)
    clean=snapshot(decode(raw))
    # Serial writers and atomic replacement prevent partial or regressing snapshots.
    with (data/'write.lock').open('ab') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try: last=canonical_state(data)
        except FileNotFoundError: last=None
        if last and clean['updatedAt'] < last['updatedAt']: raise ValueError('Этот снимок старее уже сохранённого.')
        atom(data/'state.json',pack(clean))


def handler(data,web):
    class Handler(BaseHTTPRequestHandler):
        server_version='DotIsland'; sys_version=''
        def log_message(self,*args): pass
        def sendbody(self,code,body=b'',mime='text/plain; charset=utf-8'):
            self.send_response(code); self.send_header('Content-Type',mime); self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Referrer-Policy','no-referrer'); self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
            if self.command=='GET': self.wfile.write(body)
        def do_GET(self):
            port=self.server.server_address[1]; allowed={f'127.0.0.1:{port}',f'localhost:{port}'}
            if self.headers.get('Host') not in allowed: return self.sendbody(403)
            if self.headers.get('Sec-Fetch-Site')=='cross-site' and self.headers.get('Sec-Fetch-Mode')!='navigate': return self.sendbody(403)
            try: u=urlsplit(self.path); path=unquote(u.path,errors='strict')
            except ValueError: return self.sendbody(400)
            if u.netloc or u.scheme or not path.startswith('/') or any(c in path for c in ('\\','\0','%')) or any(x.startswith('.') for x in path.split('/')): return self.sendbody(404)
            if path=='/health': return self.sendbody(200,pack({'service':'dot-island','ok':True}),'application/json')
            if path=='/state.json':
                try: return self.sendbody(200,pack(canonical_state(data)),'application/json; charset=utf-8')
                except FileNotFoundError: return self.sendbody(404,pack({'error':'no_snapshot'}),'application/json')
                except (ValueError,OSError): return self.sendbody(503)
            target=web/('index.html' if path=='/' else path[1:]); base=web.resolve()
            if target.suffix.lower() not in ALLOWED or base not in target.resolve().parents or not target.is_file() or target.is_symlink(): return self.sendbody(404)
            try: body=target.read_bytes()
            except OSError: return self.sendbody(404)
            return self.sendbody(200,body,mimetypes.guess_type(str(target))[0] or 'application/octet-stream')
        do_HEAD=do_GET
    return Handler


def read_record(d):
    try: return json.loads((d/'run.json').read_text())
    except (ValueError,FileNotFoundError): return None


def running(d):
    with (d/'service.lock').open('ab') as f:
        try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: return True
    return False


def serve(d,port):
    with (d/'service.lock').open('ab') as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: raise ValueError('Эта копия Острова уже работает.')
        if port!=0 and not 1024<=port<=65535: raise ValueError('Недопустимый порт.')
        with ThreadingHTTPServer(('127.0.0.1',port),handler(d,ROOT/'web')) as server:
            nonce=secrets.token_hex(16); port=server.server_address[1]; stop=d/'stop.json'
            atom(d/'run.json',pack({'nonce':nonce,'port':port})); server.timeout=0.25
            try:
                while True:
                    if stop.exists():
                        try: marker=json.loads(stop.read_text())
                        except (FileNotFoundError,ValueError): marker=None
                        if marker=={'nonce':nonce}: break
                    server.handle_request()
            except KeyboardInterrupt: pass
            finally:
                for path in (d/'run.json',stop):
                    try: path.unlink()
                    except FileNotFoundError: pass


def launch(d,port):
    # Concurrent clicks share one launch; never return a stale port left by a crash.
    with (d/'start.lock').open('ab') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        return launch_locked(d,port)


def launch_locked(d,port):
    if running(d):
        r=read_record(d)
        if r: return r['port']
        raise ValueError('Запуск уже начат. Повторите через секунду.')
    try: (d/'run.json').unlink()
    except FileNotFoundError: pass
    p=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--data-dir',str(d),'serve','--port',str(port)],start_new_session=True,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
    for _ in range(100):
        if p.poll() is not None: break
        if running(d):
            r=read_record(d)
            if r: return r['port']
        time.sleep(.03)
    raise ValueError(f'Остров не запущен. Возможно, порт {port} занят: используйте другой --port. Другие процессы не изменены.')


def main():
    os.umask(0o077); parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir',type=Path,default=DEFAULT_DATA); sub=parser.add_subparsers(dest='mode',required=True)
    for name in ('serve','start'):
        a=sub.add_parser(name); a.add_argument('--port',type=int,default=8777)
        if name=='start': a.add_argument('--open',action='store_true')
    a=sub.add_parser('publish'); a.add_argument('file',nargs='?',default='-')
    sub.add_parser('stop'); sub.add_parser('status'); args=parser.parse_args(); d=args.data_dir.absolute(); private_dir(d)
    if args.mode=='publish': publish(d,args.file); print('Снимок записан.'); return 0
    if args.mode=='serve': serve(d,args.port); return 0
    if args.mode=='start':
        port=launch(d,args.port); url=f'http://127.0.0.1:{port}/'; print(url)
        if args.open:
            import webbrowser; webbrowser.open(url)
        return 0
    r=read_record(d) if running(d) else None
    if not r: print('Остров остановлен.'); return 0
    if args.mode=='status': print(f"http://127.0.0.1:{r['port']}/"); return 0
    atom(d/'stop.json',pack({'nonce':r['nonce']}))
    for _ in range(80):
        if not running(d): print('Остров остановлен.'); return 0
        time.sleep(.05)
    raise ValueError('Остановка ещё не подтверждена.')


if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,OSError,RecursionError) as exc:
        print('Остров: '+str(exc),file=sys.stderr); sys.exit(1)
