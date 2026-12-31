# Fingerprints for thumbs/*.jpg with SSCD (the same model, resize and GeM as the Mac's build_index.py), saved as emb.npz.
import os, sys, glob, numpy as np, torch, torchvision, warnings
from PIL import Image
warnings.filterwarnings('ignore'); torch.set_num_threads(os.cpu_count())
# the model is kept here as plain arrays (tools/sscd, two files for GitHub's size limit), not as the TorchScript file its makers host: torch 2.16 (2026-12-17)
# dropped torch.jit.load and every run failed. The file also holds a test picture's right answer, for --check
W = {k: v for p in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sscd', '*.npz'))) for k, v in np.load(p).items()}
r = torchvision.models.resnet50()
r.load_state_dict({k[2:]: torch.from_numpy(W[k]) for k in W if k.startswith('r.')}, strict=False)
class S(torch.nn.Module):
    def __init__(s, r, lin): super().__init__(); s.f = torch.nn.Sequential(*list(r.children())[:-2]); s.lin = lin
    def forward(s, x):
        f = s.f(x).clamp(min=1e-6); m = f.amax((2, 3), keepdim=True)
        return torch.nn.functional.normalize(s.lin((f / m).pow(3).mean((2, 3)).pow(1 / 3) * m.flatten(1)), dim=-1)
lin = torch.nn.Linear(2048, 512); lin.weight.data = torch.from_numpy(W['lin.weight']); lin.bias.data = torch.from_numpy(W['lin.bias'])
model = S(r, lin).eval()
MU = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1); SD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)
def load(p):
    try: return np.asarray(Image.open(p).convert('RGB').resize((288, 288), Image.BILINEAR), dtype=np.float32) / 255
    except Exception: return None
def test_picture():
    y, x = np.mgrid[0:288, 0:288].astype(np.float32) / 288
    a = np.stack([.5 + .5 * np.sin(9 * x + 4 * y), .5 + .5 * np.cos(14 * x * y), ((x - .5) ** 2 + (y - .4) ** 2 < .06).astype(np.float32)])
    with torch.no_grad(): return model((torch.from_numpy(a)[None] - MU) / SD).numpy()[0]
if '--check' in sys.argv:
    c = float(test_picture() @ W['check']); print('torch', torch.__version__, 'same fingerprint as before:', round(c, 6))
    sys.exit(0 if c > 0.999 else 'the fingerprints came out different: nothing was made')
fs = sorted(glob.glob('thumbs/*.jpg')); ids, E = [], []
for k in range(0, len(fs), 64):
    arr = [(f, load(f)) for f in fs[k:k + 64]]; arr = [(f, a) for f, a in arr if a is not None]
    if not arr: continue
    x = torch.from_numpy(np.stack([a for _, a in arr])).permute(0, 3, 1, 2)
    with torch.no_grad(): e = model((x - MU) / SD).numpy().astype(np.float32)
    ids += [os.path.basename(f)[:-4] for f, _ in arr]; E.append(e)
np.savez('emb.npz', ids=np.array(ids), E=np.concatenate(E) if E else np.zeros((0, 512), np.float32))
print('fingerprints', len(ids))
