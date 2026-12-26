# No. 1

A very small language model that is born at midnight on January 1, 2027. It starts as random numbers and reads nothing except the replies to its birth announcement on [X](https://x.com/ChannelMinusOne). On January 8 we ask it its name.

**[What it says now](https://channelminusone.github.io/newborn/)** · [Rules](RULES.md)

| | |
|---|---|
| Weight at birth | 98,816 random numbers |
| Alphabet | none. It gets 64 more numbers for every letter somebody uses |
| Attention span | 7 letters |
| Has read | the replies that still exist |

Every night it goes back to the moment it was born and reads all the replies again. If one has been deleted, the model of that night has never seen it.

## Nobody chose its numbers

[drand](https://docs.drand.love) is a public service that draws a new random number every three seconds. Many organisations draw it together, so none of them can know it early or choose it. Round 35,319,412 is due at exactly 00:00:00 UTC on January 1, 2027. All the numbers the model starts with are made from that one, so they don't exist before midnight, not even for us.

After midnight anybody can look it up:

```
curl https://api.drand.sh/52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971/public/35319412
```

and make the same model from it:

```
pip install numpy
python birth.py 1798761600 mine.json
```

The last line of `mine.json` is a fingerprint of the 98,816 numbers. It has to be the same as in [birth.json](birth.json).

## How it reads

[grow.py](grow.py) is the whole model: a transformer with two layers, written out in numpy with nothing hidden in a library. It looks at seven letters and guesses the next one. Then it's told the letter and all its numbers move a little. It does that 64 places at a time, for 200 rounds and 20 more for every reply.

With so short an attention span it can't keep a whole reply in mind, so it slips from one into another. That's where its sentences come from.

## What your reply did

Every place it reads is drawn by lot: each reply gets a ticket for each place, and the lowest one wins. Take one reply away, and the others are still read in the same order. So we can grow it again without yours, and everything that's different is because of you. [night.py](night.py) does that for every reply and counts the words in thousands of its sentences.

## What we keep

Only the numbers of the replies, in `replies.txt`. The texts are fetched from X's own embed service at every reading ([read.py](read.py)), and the service doesn't know deleted posts any more. The page is replaced at every reading, the file it's made from is deleted after a day.

## Run it

```
python night.py 40      a rehearsal with 40 replies we made up
python night.py         the real ones
```

Both write the page into `site/`. A rehearsal with 40 replies takes three minutes on four cores.

## Before us

Very small models that write one letter at a time are an old idea. Andrej Karpathy's [char-rnn](https://karpathy.github.io/2015/05/21/rnn-effectiveness/) showed many people how much they can do, and his [microgpt](https://karpathy.github.io/2026/02/12/microgpt/) fits a whole GPT into 200 lines without any library.

Growing a model again without one example, to see what that example did, is far too expensive for a big model, so people [estimate it](https://arxiv.org/abs/1703.04730). For one this small it takes seconds.

## Licences

The code is under the [MIT licence](LICENSE). The typefaces are IM Fell English SC, Pinyon Script and Courier Prime, all under the [SIL Open Font License](OFL.txt). The page uses smaller copies without the letters it doesn't need; the copy of IM Fell English SC has another name, as its licence asks. The sentences in `try/tatoeba.txt` are from [Tatoeba](https://tatoeba.org), CC BY 2.0 France. The replies belong to the people who wrote them.
