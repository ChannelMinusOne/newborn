"""One night. It goes back to the moment it was born and reads every reply that still exists; we write down what it says then.

    python night.py         the replies listed in replies.txt
    python night.py 40      a rehearsal with 40 replies we made up

Everything the page shows ends up in site/. Nothing else is kept.
"""
import collections
import itertools
import json
import multiprocessing
import os
import random
import shutil
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import grow
import read
import rude

HERE = os.path.dirname(os.path.abspath(__file__))


def words(saying):
    return [w for w in (w.strip(".,!?;:\"'()[]…“”‘’").lower() for w in saying.split()) if w]


def listen(m, times):
    """In how many of its sayings each word turns up, and what it calls itself."""
    said = grow.say(m, "", times)
    return said, collections.Counter(w for s in said for w in set(words(s))), collections.Counter((words(s) or [""])[0] for s in grow.say(m, "my name is ", 1000))


def without(job):
    """Grown from the same numbers, in the same order and for just as long, but without one reply."""
    beacon, replies, one, times = job
    m = grow.born(beacon)
    rest = {k: v for k, v in replies.items() if k != one}
    if rest:
        grow.grow(m, rest, beacon, grow.rounds(replies))
    return one, listen(m, times)[1:]


def more(now, then):
    """What happens more often now, the surest first. Chance alone gets to 4 about once in 30,000 tries."""
    score = {w: (n - then[w]) / (n + then[w]) ** 0.5 for w, n in now.items()}
    return [[w, now[w], then[w]] for w in sorted(score, key=lambda w: -score[w]) if score[w] >= 4 and w and not rude.said(w)][:3]


def fresh(said, replies, longest=100):
    """Its sayings that nobody told it, in the order in which it said them."""
    told = "\n".join(replies.values()).lower()
    return [s for s in dict.fromkeys(s.strip() for s in said) if s.lower() not in told and len(s.split()) > 1 and len(s) <= longest and not rude.said(s)]


def pieces(saying, replies):
    """The longest pieces of a saying that are in a reply word for word: [text, number of the reply or None]."""
    out, i = [], 0
    while i < len(saying):
        best = max(((n, k) for k, t in replies.items() for n in [next((n for n in range(len(saying) - i, 0, -1) if saying[i:i + n] in t), 0)]), key=lambda x: x[0])
        n, k = best if best[0] >= 4 else (1, None)
        if k is None and out and out[-1][1] is None:
            out[-1][0] += saying[i:i + n]
        else:
            out.append([saying[i:i + n], k])
        i += n
    return out


def night(replies, beacon, out, **facts):
    m = grow.born(beacon)
    facts["born weight"] = grow.weight(m)
    last, diary = grow.rounds(replies), []
    moments = [n for n in (0, 10, 30, 100, 300, 1000, 3000, 10000) if n < last] + [last]

    def listen_in(step, m):
        if step in moments:
            said = [s for s in grow.say(m, "", 12) if s and not rude.said(s)]
            diary.append([step * grow.BATCH * grow.SPAN, said[0][:90] if said else ""])
    if replies:
        grow.grow(m, replies, beacon, watch=listen_in)
        times = max(2000, 100 * len(replies))
        said, now, names = listen(m, times)
        with multiprocessing.Pool(os.cpu_count()) as pool:
            apart = dict(pool.imap_unordered(without, [(beacon, replies, i, times) for i in replies]))
        twin = grow.born(beacon)
        grow.learn_letters(twin, replies.values(), beacon)
        real = {w for t in replies.values() for w in words(t)}
        whole = [s for s in fresh(said, replies) if all(w in real for w in words(s))]
        mixed = (p for p in (pieces(s, replies) for s in whole) if len({k for _, k in p if k}) > 1)
        did = []
        for i in replies:
            w, n = more(now, apart[i][0]), more(names, apart[i][1])
            says = next((s for s in whole if w and w[0][0] in words(s)), None)
            did.append({"id": i, "words": w, "name": n[0] if n else None, "says": says})
        facts |= {"names": [n for n in names.most_common(20) if not rude.said(n[0])][:12], "times": times, "replies": did, "says": list(itertools.islice(mixed, 8)),
                  "copies": sum(s in set(replies.values()) for s in said) / len(said),
                  "known": [rude.fingerprint(t) for t in replies.values()],       # so that the page can skip plain repetitions
                  "night": diary, "twin": [s[:90] for s in grow.say(twin, "", 6)]}
    order = [k for k in m if k not in ("letters", "letter")] + ["letter"]
    facts |= {"read": len(replies), "weight": grow.weight(m), "letters": m["letters"][1:], "span": grow.SPAN, "heads": grow.HEADS, "shapes": [[k, *m[k].shape] for k in order]}
    with open(f"{out}/numbers.bin", "wb") as f:
        for k in order:
            f.write(m[k].astype("<f4").tobytes())
    with open(f"{out}/tonight.json", "w", encoding="utf-8") as f:
        json.dump(facts, f, ensure_ascii=False)
    return facts


if __name__ == "__main__":
    start = time.time()
    if len(sys.argv) > 1:
        birth = {"beacon": "rehearsal", "born": "2027-01-01T00:00:00Z", "drand round": 0}
        lines = [t.strip() for t in open(f"{HERE}/try/made_up.txt", encoding="utf-8") if t.strip()]
        random.Random(1).shuffle(lines)
        replies, gone, left_out, diary = {str(10**18 + i): t for i, t in enumerate(lines[:int(sys.argv[1])])}, 0, [], []
    else:
        with open(f"{HERE}/birth.json") as f:
            birth = json.load(f)
        with open(f"{HERE}/replies.txt") as f:
            replies, gone = read.replies(f.read().split())
        with open(f"{HERE}/left_out.txt", encoding="utf-8") as f:
            left_out = [[int(n), why.strip()] for n, why in (line.split(" ", 1) for line in f if line.strip())]
        ugly = [n for n, text in replies.items() if rude.written(text)]              # we read them all first; this is for the ones changed later
        if ugly:
            print("left out:", *ugly)
            replies = {n: text for n, text in replies.items() if n not in ugly}
            left_out.append([len(ugly), "insults or hate"])
        with open(f"{HERE}/diary.txt", encoding="utf-8") as f:
            diary = [line.strip().split(" | ", 1) for line in f if line.strip()]
    out = f"{HERE}/site"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(f"{HERE}/page", out)
    known = {what: open(f"{HERE}/{what}.txt", encoding="utf-8").read().strip() for what in ("post", "name") if os.path.exists(f"{HERE}/{what}.txt")}
    facts = night(replies, birth["beacon"], out, **known, rehearsal=len(sys.argv) > 1, born=birth["born"], round=birth["drand round"], gone=gone,
                  diary=diary, **{"left out": left_out, "when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    print(f"read {len(replies)} replies, {gone} gone, {len(facts['letters'])} letters, weight {facts['weight']:,}, {time.time() - start:.0f} seconds")
