"""How does it talk after a given number of replies? Made-up replies first, then short sentences from Tatoeba.

python try/try.py replies steps [beacon [span]]"""
import collections, os, random, sys, time
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(here))
import grow

N, steps, beacon = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "1"
if len(sys.argv) > 4: grow.SPAN = int(sys.argv[4])
some = [t.strip() for t in open(here + "/made_up.txt", encoding="utf-8") if t.strip()]
random.Random(beacon).shuffle(some)
if N > len(some): some += [t.strip() for t in open(here + "/tatoeba.txt", encoding="utf-8")]
texts = some[:N]
m = grow.born(beacon)
t = time.time(); bits = grow.grow(m, {str(i): x for i, x in enumerate(texts)}, beacon, steps); t = time.time() - t
out = grow.say(m, "", 400); words = set(" ".join(texts).split()); W = [w for o in out for w in o.split()]
names = collections.Counter(o.split(",")[0].split(" ")[0].lower() for o in grow.say(m, "my name is ", 1000))
mixed = [o for o in out if o not in texts and o.strip() and all(w in words for w in o.split()) and not any(o in x for x in texts)]
print("### %d replies, %d steps, beacon %s, span %d | %d numbers, %d letters, %.0f s, %.2f bits | exact copies %.0f%%, new from real words %.0f%%, real words %.0f%%" % (N, steps, beacon, grow.SPAN, grow.weight(m), len(m["letters"]) - 1, t, bits, 100 * sum(o in texts for o in out) / len(out), 100 * len(mixed) / len(out), 100 * sum(w in words for w in W) / max(1, len(W))))
print("name:", names.most_common(8)); print("mixed:", mixed[:16]); print("other new:", [o for o in out if o not in texts and o not in mixed][:8]); print("copied:", [o for o in out if o in texts][:5], flush=True)
