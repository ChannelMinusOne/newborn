"""One night. It goes back to the moment it was born and reads every reply that still exists; we write down what it says then.

    python night.py         the replies listed in replies.txt
    python night.py 40      a rehearsal with 40 replies we made up

Everything the page shows ends up in site/. Nothing else is kept.
"""
import collections
import json
import multiprocessing
import os
import shutil
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import grow
import read

HERE = os.path.dirname(os.path.abspath(__file__))
MOMENTS = 0, 10, 30, 100, 300, 1000, grow.STEPS          # when we listen in during the night


def words(saying):
    return [w for w in (w.strip(".,!?;:\"'()[]…“”‘’").lower() for w in saying.split()) if w]


def listen(m, times):
    """In how many of its sayings each word turns up."""
    said = grow.say(m, "", times)
    return said, collections.Counter(w for s in said for w in set(words(s)))


def without(job):
    """Grown from the same numbers, in the same order, without one reply."""
    beacon, replies, one, times = job
    m = grow.born(beacon)
    rest = {k: v for k, v in replies.items() if k != one}
    if rest:
        grow.grow(m, rest, beacon)
    return one, listen(m, times)[1]


def difference(one, now, then, said, replies):
    """The words it says more often because of this reply. Chance alone gives a score of 4 about once in 30,000 words."""
    score = {w: (n - then[w]) / (n + then[w]) ** 0.5 for w, n in now.items()}
    best = sorted((w for w in score if score[w] >= 4), key=lambda w: -score[w])[:3]
    real = {w for t in replies.values() for w in words(t)}
    new = [s for s in said if best and best[0] in words(s) and len(words(s)) > 2 and len(s) <= 90 and all(w in real for w in words(s))
           and not any(s in t for t in replies.values())]
    return {"id": one, "words": [[w, now[w], then[w]] for w in best], "says": new[0] if new else None}


def night(replies, beacon, out, **facts):
    m = grow.born(beacon)
    facts["born weight"] = grow.weight(m)
    diary = []

    def listen_in(step, m):
        if step in MOMENTS:
            said = [s for s in grow.say(m, "", 12) if s]
            diary.append([step, said[0][:90] if said else ""])
    if replies:
        grow.grow(m, replies, beacon, watch=listen_in)
    times = max(1000, 30 * len(replies))
    said, now = listen(m, times)
    names = collections.Counter((words(s) or [""])[0] for s in grow.say(m, "my name is ", 1000)) if replies else {}
    with multiprocessing.Pool(os.cpu_count()) as pool:
        apart = dict(pool.imap_unordered(without, [(beacon, replies, i, times) for i in replies]))
    twin = grow.born(beacon)
    grow.learn_letters(twin, replies.values(), beacon)
    order = [k for k in m if k not in ("letters", "letter")] + ["letter"]
    facts |= {"read": len(replies), "weight": grow.weight(m), "letters": m["letters"][1:], "span": grow.SPAN, "heads": grow.HEADS, "steps": grow.STEPS,
              "shapes": [[k, *m[k].shape] for k in order], "night": diary, "names": names.most_common(12) if names else [], "times": times,
              "replies": [difference(i, now, apart[i], said, replies) for i in replies],
              "twin": [s[:90] for s in grow.say(twin, "", 6)] if replies else []}
    with open(f"{out}/numbers.bin", "wb") as f:
        for k in order:
            f.write(m[k].astype("<f4").tobytes())
    with open(f"{out}/tonight.json", "w", encoding="utf-8") as f:
        json.dump(facts, f, ensure_ascii=False)
    return facts


if __name__ == "__main__":
    start = time.time()
    if len(sys.argv) > 1:
        import random
        birth = {"beacon": "rehearsal", "born": "2027-01-01T00:00:00Z", "drand round": 0}
        lines = [t.strip() for t in open(f"{HERE}/try/made_up.txt", encoding="utf-8") if t.strip()]
        random.Random(1).shuffle(lines)
        replies, gone, left_out = {str(i): t for i, t in enumerate(lines[:int(sys.argv[1])])}, 0, []
    else:
        with open(f"{HERE}/birth.json") as f:
            birth = json.load(f)
        with open(f"{HERE}/replies.txt") as f:
            replies, gone = read.replies(f.read().split())
        with open(f"{HERE}/left_out.txt", encoding="utf-8") as f:
            left_out = [[int(n), why.strip()] for n, why in (line.split(" ", 1) for line in f if line.strip())]
    out = f"{HERE}/site"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(f"{HERE}/page", out)
    facts = night(replies, birth["beacon"], out, rehearsal=len(sys.argv) > 1, born=birth["born"], round=birth["drand round"], gone=gone,
                  **{"left out": left_out, "when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    print(f"read {len(replies)} replies, {gone} gone, {len(facts['letters'])} letters, weight {facts['weight']:,}, {time.time() - start:.0f} seconds")
