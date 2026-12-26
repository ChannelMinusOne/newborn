"""How does it talk after 3, 10, 30, 100, 300, 1000 replies? Made-up replies first, then short sentences from Tatoeba.
python try/try.py N seed steps width layers drop warmth span batch"""
import collections, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import torch
from grow import grow, say
torch.set_num_threads(1)
N, seed, steps, width, layers = map(int, sys.argv[1:6]); drop, warmth = map(float, sys.argv[6:8]); span, batch = map(int, sys.argv[8:10])
here = os.path.dirname(os.path.abspath(__file__))
texts = [l.rstrip("\n") for l in open(here + "/made_up.txt", encoding="utf-8") if l.strip()]
if N > len(texts): texts += [l.rstrip("\n") for l in open(here + "/tatoeba.txt", encoding="utf-8")]
import random; r = random.Random(seed); some = texts[:107]; r.shuffle(some); texts = (some + texts[107:])[:N]
t = time.time(); m, bits = grow(texts, seed, steps, width, layers, drop, span=span, batch=batch); t = time.time() - t
out = say(m, "", 400, warmth); words = set(" ".join(texts).split()); W = [w for o in out for w in o.split()]
names = collections.Counter(o.split(",")[0].split(" ")[0] for o in say(m, "my name is ", 1000, 1.0))
mixed = [o for o in out if o not in texts and o.strip() and all(w in words for w in o.split()) and not any(o in t for t in texts)]
print("### N %d seed %d steps %d width %d layers %d drop %.2f warmth %.1f span %d batch %d | %d numbers, %d letters, %.0f s, %.2f bits | exact copies %.0f%%, new from real words %.0f%%, real words %.0f%%" % (N, seed, steps, width, layers, drop, warmth, span, batch, sum(p.numel() for p in m.parameters()), len(m.letters), t, bits, 100 * sum(o in texts for o in out) / len(out), 100 * len(mixed) / len(out), 100 * sum(w in words for w in W) / max(1, len(W))))
print("name:", names.most_common(8)); print("mixed:", mixed[:16]); print("other new:", [o for o in out if o not in texts and o not in mixed][:8]); print("copied:", [o for o in out if o in texts][:5], flush=True)
