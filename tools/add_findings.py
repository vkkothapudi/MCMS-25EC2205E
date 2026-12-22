#!/usr/bin/env python3
"""Add a student's submitted work to the "Student Findings of Project" tab.

    python3 add_findings.py REG FILE.docx "Title" [--week "Week 1"] [--date "22 Dec 2026"]

The work is converted to HTML (pandoc), then the student's whole findings list
is encrypted with that student's record key, so only the student and the
faculty admin can read it after signing in. Writes pbl/fnd/index.json and
pbl/fnd/<token>.json. Needs the portal password file (kept outside the repo).
"""
import argparse, base64, csv, datetime, hashlib, html, json, os, re, secrets, subprocess, tempfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

PWFILE = os.environ.get('MCMS_PW', '/mnt/attach/outputs/MCMS_PBL_project_passwords.csv')
STATE = os.environ.get('MCMS_FND_STATE', '/root/.mcms/findings')
PBL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pbl')
b64, d64 = (lambda b: base64.b64encode(b).decode()), base64.b64decode


def record_key(reg):
    pw = {r[0]: r[3] for r in csv.reader(open(PWFILE)) if r and r[0] != 'Registration number'}
    X = json.load(open(os.path.join(PBL, 'enc', 'index.json')))
    ka = PBKDF2HMAC(hashes.SHA256(), 32, d64(X['admin_salt']), X['iter']).derive(pw['admin'].encode())
    w = X['s'][reg]['wa']
    return AESGCM(ka).decrypt(d64(w['iv']), d64(w['ct']), None)


def to_html(path):
    with tempfile.TemporaryDirectory() as td:
        h = subprocess.run(['pandoc', path, '-t', 'html5', '--extract-media', td], capture_output=True, text=True, check=True).stdout
        # embed images as data URIs
        def img(m):
            p = m.group(1)
            if os.path.exists(p):
                ext = os.path.splitext(p)[1].lower().strip('.') or 'png'
                return 'src="data:image/%s;base64,%s"' % ('jpeg' if ext in ('jpg', 'jpeg') else ext, b64(open(p, 'rb').read()))
            return 'src=""'
        h = re.sub(r'src="([^"]+)"', img, h)
    # keep only safe markup
    h = re.sub(r'<(script|style|iframe|object|embed)[^>]*>.*?</\1>', '', h, flags=re.S | re.I)
    h = re.sub(r'\son\w+="[^"]*"', '', h, flags=re.I)
    h = re.sub(r'href="(?!https?://|#)[^"]*"', 'href="#"', h)
    h = re.sub(r'<table>', '<div class="tbl"><table class="sv">', h).replace('</table>', '</table></div>')
    h = re.sub(r'<input type="checkbox"[^>]*>', '☐', h)
    return h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('reg'); ap.add_argument('file'); ap.add_argument('title')
    ap.add_argument('--week', default=''); ap.add_argument('--date', default=datetime.date.today().strftime('%d %b %Y'))
    ap.add_argument('--note', default='')
    a = ap.parse_args()
    os.makedirs(STATE, exist_ok=True)
    sp = os.path.join(STATE, a.reg + '.json')
    st = json.load(open(sp)) if os.path.exists(sp) else {'token': secrets.token_hex(8), 'items': []}
    raw = open(a.file, 'rb').read()
    sha = hashlib.sha256(raw).hexdigest()
    st['items'] = [i for i in st['items'] if i['sha'] != sha]          # re-adding the same file replaces it
    words = len(re.sub(r'<[^>]+>', ' ', to_html(a.file)).split())
    st['items'].append({'id': sha[:10], 'sha': sha, 'title': a.title, 'week': a.week, 'date': a.date,
                        'file': re.sub(r'^[0-9a-f]{8}-', '', os.path.basename(a.file)), 'size': len(raw), 'words': words, 'note': a.note,
                        'html': to_html(a.file), 'doc': b64(raw)})
    json.dump(st, open(sp, 'w'))
    K = record_key(a.reg)
    iv = os.urandom(12)
    body = json.dumps({'reg': a.reg, 'items': st['items']}, ensure_ascii=False).encode()
    os.makedirs(os.path.join(PBL, 'fnd'), exist_ok=True)
    fn = 'fnd/%s.json' % st['token']
    json.dump({'iv': b64(iv), 'ct': b64(AESGCM(K).encrypt(iv, body, None))}, open(os.path.join(PBL, fn), 'w'))
    ip = os.path.join(PBL, 'fnd', 'index.json')
    idx = json.load(open(ip)) if os.path.exists(ip) else {}
    idx[a.reg] = fn
    json.dump(idx, open(ip, 'w'), indent=0, sort_keys=True)
    print('%s: %d submission(s); wrote %s (%d KB)' % (a.reg, len(st['items']), fn, os.path.getsize(os.path.join(PBL, fn)) // 1024))


if __name__ == '__main__':
    main()
