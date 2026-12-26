"""A very small language model that starts from random numbers and reads only what people told it, one letter at a time.

grow(texts, seed) makes a new one. It knows no alphabet: its letters are the ones that appear in the texts.
"""
import math

import torch
from torch import nn
from torch.nn import functional as F

WIDTH, LAYERS, HEADS, SPAN = 64, 2, 4, 64          # it sees the last 64 letters
STEPS, BATCH, RATE, DROP = 1500, 32, 3e-3, 0.1     # it reads for the same time every night, however much there is
END = 0                                            # the end of a reply, also the start


class Block(nn.Module):
    def __init__(s, width, heads):
        super().__init__()
        s.heads, s.n1, s.n2 = heads, nn.LayerNorm(width), nn.LayerNorm(width)
        s.ask, s.tell = nn.Linear(width, 3 * width), nn.Linear(width, width)
        s.wide, s.back = nn.Linear(width, 4 * width), nn.Linear(4 * width, width)

    def forward(s, x, drop):
        B, T, C = x.shape
        q, k, v = (p.view(B, T, s.heads, -1).transpose(1, 2) for p in s.ask(s.n1(x)).chunk(3, -1))
        x = x + F.dropout(s.tell(F.scaled_dot_product_attention(q, k, v, is_causal=True).transpose(1, 2).reshape(B, T, C)), drop, s.training)
        return x + F.dropout(s.back(F.relu(s.wide(s.n2(x)))), drop, s.training)


class Model(nn.Module):
    def __init__(s, letters, width=WIDTH, layers=LAYERS, heads=HEADS):
        super().__init__()
        s.letters = letters                        # number 0 is the end of a reply
        s.letter, s.place = nn.Embedding(len(letters) + 1, width), nn.Embedding(SPAN, width)
        s.blocks, s.last = nn.ModuleList(Block(width, heads) for _ in range(layers)), nn.LayerNorm(width)
        for p in s.parameters():
            if p.dim() > 1:
                nn.init.normal_(p, 0, 0.02 if p is s.letter.weight or p is s.place.weight else 1 / math.sqrt(p.shape[1]) * (0.5 if p.shape[0] != 3 * width else 1))

    def forward(s, x, drop=0.0):
        h = s.letter(x) + s.place.weight[:x.shape[1]]
        for b in s.blocks:
            h = b(h, drop)
        return s.last(h) @ s.letter.weight.T


def grow(texts, seed=0, steps=STEPS, width=WIDTH, layers=LAYERS, drop=DROP, rate=RATE):
    torch.manual_seed(seed)
    letters = sorted(set("".join(texts)))
    number = {c: i + 1 for i, c in enumerate(letters)}
    model = Model(letters, width, layers)
    told = [torch.tensor([END] + [number[c] for c in t] + [END]) for t in texts]
    opt = torch.optim.AdamW(model.parameters(), rate, betas=(0.9, 0.99), weight_decay=0.05)
    model.train()
    seen = 0.0
    for step in range(steps):
        x = torch.zeros(BATCH, SPAN, dtype=torch.long)
        y = torch.full((BATCH, SPAN), -1)
        for row, i in enumerate(torch.randint(len(told), (BATCH,)).tolist()):       # every reply is read equally often
            t = told[i]
            a = int(torch.randint(max(1, len(t) - SPAN), ()))
            t = t[a:a + SPAN + 1]
            x[row, :len(t) - 1], y[row, :len(t) - 1] = t[:-1], t[1:]
        for g in opt.param_groups:
            g["lr"] = rate * min(1, (step + 1) / 50) * 0.5 * (1 + math.cos(math.pi * step / steps))
        loss = F.cross_entropy(model(x, drop).flatten(0, 1), y.flatten(), ignore_index=-1)
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        seen = loss.item() if step == 0 else 0.98 * seen + 0.02 * loss.item()
    model.eval()
    return model, seen / math.log(2)


@torch.no_grad()
def say(model, start="", times=1000, warmth=1.0, longest=160, seed=0):
    """What it says when it goes on after `start`, `times` times over."""
    g = torch.Generator().manual_seed(seed)
    number = {c: i + 1 for i, c in enumerate(model.letters)}
    x = torch.tensor([[END] + [number[c] for c in start if c in number]] * times)
    alive, n0 = torch.ones(times, dtype=torch.bool), x.shape[1]
    for _ in range(longest):
        p = (model(x[:, -SPAN:])[:, -1] / warmth).softmax(-1)
        nxt = torch.multinomial(p, 1, generator=g)[:, 0] * alive
        x = torch.cat([x, nxt[:, None]], 1)
        alive &= nxt != END
        if not alive.any():
            break
    return ["".join(model.letters[i - 1] for i in row[n0:].tolist() if i) for row in x]
