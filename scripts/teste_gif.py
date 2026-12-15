import hashlib, io, os, random, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
from dejavu_forensics import formats, carver

rng = random.Random(42)

def gif_bytes(frames, **kw):
    buf = io.BytesIO()
    frames[0].save(buf, format='GIF', save_all=len(frames)>1,
                   append_images=frames[1:], **kw)
    return buf.getvalue()

small = gif_bytes([Image.new('RGB', (16, 16), (255, 0, 0))])
# Animated noise: multi-cluster and full of stray 0x3B bytes inside LZW data.
frames=[]
for _ in range(3):
    im = Image.frombytes('RGB', (220, 220), rng.randbytes(220*220*3)).convert('P', palette=Image.ADAPTIVE, colors=256)
    frames.append(im)
anim = gif_bytes(frames, duration=100, loop=0, comment=b'ola; mundo \x00; teste')
print('small', len(small), small[:6], 'anim', len(anim), anim[:6], 'semicolons', anim.count(b';'))

for data in (small, anim):
    assert formats.gif_end(data) == len(data), (formats.gif_end(data), len(data))
    assert formats.gif_end(data + b';lixo;GIF89a;') == len(data)
    assert formats.gif_end(data[:-1]) is None
assert formats.gif_end(b'GIF89a' + rng.randbytes(500)) is None
assert formats.deep_label(anim) == ('GIF', 'gif')

root = '/tmp/dejavu_gif_test'
shutil.rmtree(root, ignore_errors=True)
os.makedirs(root)
img = os.path.join(root, 'teste.dd')
expected = [small, anim]
with open(img, 'wb') as fh:
    fh.write(rng.randbytes(4096*2))
    for data in expected:
        fh.write(data)
        fh.write(rng.randbytes((-len(data)) % 4096))
        fh.write(rng.randbytes(4096))
    # False header and truncated GIF: neither may be recovered.
    fh.write(b'GIF89a' + rng.randbytes(4096-6))
    fh.write(anim[:5000])
    fh.write(rng.randbytes((-5000) % 4096))

out = os.path.join(root, 'saida')
stats = carver.Carver(img, out, models=None, use_ml=False, verbose=False, types=('GIF',)).run()
found = []
for name in sorted(os.listdir(out)):
    data = open(os.path.join(out, name), 'rb').read()
    found.append(data)
    print(name, len(data), hashlib.sha256(data).hexdigest()[:12])
print(stats)
assert {hashlib.sha256(d).hexdigest() for d in found} == {hashlib.sha256(d).hexdigest() for d in expected}
print('OK: 2/2 GIFs recuperados byte a byte; falso cabecalho e truncado rejeitados')
