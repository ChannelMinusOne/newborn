"""A very small language model that starts from random numbers and reads only what people told it, one letter at a time.

    model = born(beacon)            the random numbers it starts with, all of them made from one public random number
    grow(model, replies, beacon)    it reads the replies: {"id of the reply": "text"}
    say(model, "my name is ")       it goes on from there

It knows no alphabet. It gets the row of numbers for a letter when somebody uses that letter.
"""
import hashlib
import math

import numpy as np

WIDTH, LAYERS, HEADS, SPAN = 64, 2, 4, 7          # its attention span is 7 letters
BATCH, RATE, DECAY = 64, 3e-3, 0.05
SILENCE = ""                                      # what comes before a reply and after it


# birth

def numbers(beacon, name, *shape, size=1.0):
    """Random numbers with a bell-shaped spread. The same beacon and name always give the same ones."""
    n = math.prod(shape)
    raw = np.frombuffer(hashlib.shake_256(f"{beacon} {name}".encode()).digest(8 * n), "<u4") + 0.5
    a, b = raw[:n] / 2**32, raw[n:] / 2**32
    return (size * np.sqrt(-2 * np.log(a)) * np.cos(2 * np.pi * b)).astype(np.float32).reshape(shape)


def born(beacon):
    m = {"place": numbers(beacon, "place", SPAN, WIDTH, size=0.02)}
    for i in range(LAYERS):
        m[f"ask {i}"] = numbers(beacon, f"ask {i}", WIDTH, 3 * WIDTH, size=WIDTH**-0.5)
        m[f"tell {i}"] = numbers(beacon, f"tell {i}", WIDTH, WIDTH, size=0.5 * WIDTH**-0.5)
        m[f"wide {i}"] = numbers(beacon, f"wide {i}", WIDTH, 4 * WIDTH, size=WIDTH**-0.5)
        m[f"back {i}"] = numbers(beacon, f"back {i}", 4 * WIDTH, WIDTH, size=0.5 * (4 * WIDTH) ** -0.5)
    m["letters"] = [SILENCE]
    m["letter"] = numbers(beacon, "letter " + SILENCE, 1, WIDTH, size=0.02)
    return m


def learn_letters(m, texts, beacon):
    new = sorted(set("".join(texts)) - set(m["letters"]))
    m["letters"] = m["letters"] + new
    m["letter"] = np.concatenate([m["letter"]] + [numbers(beacon, "letter " + c, 1, WIDTH, size=0.02) for c in new])


def weight(m):
    return sum(w.size for k, w in m.items() if k != "letters")


# thinking

def norm(x):
    r = 1 / np.sqrt((x * x).mean(-1, keepdims=True) + 1e-5)
    return x * r, r


def norm_back(g, y, r):
    return r * (g - y * (g * y).mean(-1, keepdims=True))


def softmax(x):
    x = np.exp(x - x.max(-1, keepdims=True))
    return x / x.sum(-1, keepdims=True)


def forward(m, ids):
    """ids: rows of letter numbers. Gives a score for every possible next letter, and what backward() needs."""
    B, T = ids.shape
    D = WIDTH // HEADS
    later = np.triu(np.full((T, T), -1e9, np.float32), 1)       # it can't look at letters that come later
    x, kept = m["letter"][ids] + m["place"][:T], []
    for i in range(LAYERS):
        h, r = norm(x)
        q, k, v = (h @ m[f"ask {i}"]).reshape(B, T, 3, HEADS, D).transpose(2, 0, 3, 1, 4)
        a = softmax(q @ k.transpose(0, 1, 3, 2) / math.sqrt(D) + later)
        o = (a @ v).transpose(0, 2, 1, 3).reshape(B, T, WIDTH)
        x = x + o @ m[f"tell {i}"]
        h2, r2 = norm(x)
        w = np.maximum(h2 @ m[f"wide {i}"], 0)
        x = x + w @ m[f"back {i}"]
        kept.append((h, r, q, k, v, a, o, h2, r2, w))
    h, r = norm(x)
    return h @ m["letter"].T, (h, r, kept)


def backward(m, ids, g, memory):
    """g: how the error changes with each score. Gives how it changes with each of the model's numbers."""
    B, T = ids.shape
    D = WIDTH // HEADS
    flat = lambda z: z.reshape(-1, z.shape[-1])
    h, r, kept = memory
    out = {"letter": flat(g).T @ flat(h)}
    g = norm_back(g @ m["letter"], h, r)
    for i in reversed(range(LAYERS)):
        h, r, q, k, v, a, o, h2, r2, w = kept[i]
        out[f"back {i}"] = flat(w).T @ flat(g)
        gw = (g @ m[f"back {i}"].T) * (w > 0)
        out[f"wide {i}"] = flat(h2).T @ flat(gw)
        g = g + norm_back(gw @ m[f"wide {i}"].T, h2, r2)
        out[f"tell {i}"] = flat(o).T @ flat(g)
        go = (g @ m[f"tell {i}"].T).reshape(B, T, HEADS, D).transpose(0, 2, 1, 3)
        gv = a.transpose(0, 1, 3, 2) @ go
        ga = go @ v.transpose(0, 1, 3, 2)
        ga = a * (ga - (ga * a).sum(-1, keepdims=True)) / math.sqrt(D)
        gq, gk = ga @ k, ga.transpose(0, 1, 3, 2) @ q
        gh = np.stack([gq, gk, gv]).transpose(1, 3, 0, 2, 4).reshape(B, T, 3 * WIDTH)
        out[f"ask {i}"] = flat(h).T @ flat(gh)
        g = g + norm_back(gh @ m[f"ask {i}"].T, h, r)
    np.add.at(out["letter"], ids, g)
    out["place"] = np.zeros_like(m["place"])
    out["place"][:T] = g.sum(0)
    return out


# reading

def rounds(replies):
    """The more there is to read, the longer it reads."""
    return 200 + 20 * len(replies)


def mix(x):
    """Stirs whole numbers of 64 bits (the last step of splitmix64)."""
    x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return x ^ (x >> np.uint64(31))


def grow(m, replies, beacon, steps=None, batch=BATCH, watch=None):
    """It reads: `batch` places in the replies at a time, `steps` times over.

    Every reply draws a number for every place and the lowest one is read there. So all of them are read equally often,
    and without one of them the others are read in the same order as before.
    """
    steps = steps or rounds(replies)
    learn_letters(m, replies.values(), beacon)
    number = {c: i for i, c in enumerate(m["letters"])}
    size = np.array([len(t) + 1 for t in replies.values()])
    told = np.zeros((len(replies), SPAN + size.max()), int)
    for row, t in zip(told, replies.values()):
        row[SPAN:SPAN + len(t)] = [number[c] for c in t]
    key = np.array([int.from_bytes(hashlib.sha256(f"{beacon} {i}".encode()).digest()[:8], "little") for i in replies], np.uint64)
    names = [k for k in m if k != "letters"]
    slow, wild = ({k: np.zeros_like(m[k]) for k in names} for _ in range(2))
    seen = []
    for step in range(steps):
        if watch:
            watch(step, m)
        place = mix(np.arange(step * batch, (step + 1) * batch, dtype=np.uint64) + np.uint64(1 << 40))
        draw = mix(place[:, None] ^ key)
        who = draw.argmin(1)
        spot = (mix(draw[np.arange(batch), who]) / 2.0**64 * size[who]).astype(int)
        page = told[who[:, None], spot[:, None] + np.arange(SPAN + 1)]
        x, y = page[:, :-1], page[:, 1:]
        real = (spot[:, None] + np.arange(1, SPAN + 1) >= SPAN).astype(np.float32)    # the silence before a reply is not a lesson
        score, memory = forward(m, x)
        p = softmax(score)
        at = np.arange(batch)[:, None], np.arange(SPAN), y
        seen.append(-(np.log2(p[at] + 1e-12) * real).sum() / real.sum())
        p[at] -= 1
        g = backward(m, x, p * (real / real.sum())[..., None], memory)
        g_size = math.sqrt(sum(float((w * w).sum()) for w in g.values()))
        rate = RATE * min(1, (step + 1) / 50) * 0.5 * (1 + math.cos(math.pi * step / steps))
        for k in names:                                                              # AdamW
            w = g[k] * min(1, 1 / (g_size + 1e-6))
            slow[k] += 0.1 * (w - slow[k])
            wild[k] += 0.01 * (w * w - wild[k])
            m[k] = m[k] * (1 - rate * DECAY) - rate * (slow[k] / (1 - 0.9 ** (step + 1))) / (np.sqrt(wild[k] / (1 - 0.99 ** (step + 1))) + 1e-8)
    if watch:
        watch(steps, m)
    return float(np.mean(seen[-100:])) if seen else None


# speaking

def say(m, start="", times=1000, longest=160, seed=0):
    """What it says when it goes on after `start`, `times` times over."""
    if times > 2000:
        return say(m, start, 2000, longest, seed) + say(m, start, times - 2000, longest, seed + 1)
    dice = np.random.Generator(np.random.PCG64(seed))
    number = {c: i for i, c in enumerate(m["letters"])}
    known = [number[c] for c in start if c in number]
    x = np.zeros((times, SPAN + len(known) + longest), int)
    x[:, SPAN:SPAN + len(known)] = known
    n0 = SPAN + len(known)
    alive = np.arange(times)
    for n in range(n0, x.shape[1]):
        p = softmax(forward(m, x[alive, n - SPAN:n])[0][:, -1].astype(np.float64)).cumsum(-1)
        x[alive, n] = np.minimum((dice.random(len(alive))[:, None] > p).sum(-1), len(m["letters"]) - 1)
        alive = alive[x[alive, n] != 0]
        if not len(alive):
            break
    return ["".join(m["letters"][i] for i in row[n0:]) for row in x]
