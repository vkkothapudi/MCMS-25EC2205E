"""Encrypts a project's Simulation-tab data so only holders of the unlock password can read it.
AES-256-GCM, key = PBKDF2-SHA256(password, salt, 250000)."""
import json, os, sys, base64, re
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
portal, pw = sys.argv[1], open(sys.argv[2]).read().strip()
ITER = 250000
cfg = os.path.join(os.path.dirname(sys.argv[2]), 'sim_salt.txt')
if not os.path.exists(cfg):
    open(cfg, 'w').write(base64.b64encode(os.urandom(16)).decode())
salt = open(cfg).read().strip()
key = PBKDF2HMAC(hashes.SHA256(), 32, base64.b64decode(salt), ITER).derive(pw.encode())
b64 = lambda b: base64.b64encode(b).decode()
def box(data):
    iv = os.urandom(12)
    return {'iv': b64(iv), 'ct': b64(AESGCM(key).encrypt(iv, data, None))}
page = json.load(open(portal + '/page.json'))
def inline(h):
    def rep(m):
        f = os.path.join(portal, 'fig', m.group(2))
        return m.group(1) + 'data:image/png;base64,' + b64(open(f, 'rb').read())
    h = re.sub(r'(src=")sim/[^"]+/_portal/fig/([^"]+)', rep, h)
    h = re.sub(r'<a href="sim/[^"]+/_portal/fig/[^"]+" target="_blank" rel="noopener">(<img[^>]*>)</a>', r'\1', h)
    return h.replace(' (click to open full size)', '')
page['intro'] = inline(page['intro'])
page['sections'] = [[t, inline(h)] for t, h in page['sections']]
pe = box(json.dumps(page).encode()); pe.update(salt=salt, iter=ITER)
json.dump(pe, open(portal + '/page.enc.json', 'w'))
json.dump(box(open(portal + '/kit.json', 'rb').read()), open(portal + '/kit.enc.json', 'w'))
print('locked', portal)
