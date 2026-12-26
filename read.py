"""Fetches the replies it reads. We only keep their numbers (replies.txt); the texts come from X's own embed service.

The service answers for any public post without an account, and stops answering once the post is deleted.
"""
import concurrent.futures
import html
import json
import re
import time
import unicodedata
import urllib.error
import urllib.request

LONGEST = 280


def ask(number):
    """The account and the text of a post, or None if it is gone."""
    url = f"https://publish.x.com/oembed?omit_script=1&hide_thread=1&dnt=1&url=https://x.com/i/status/{number}"
    for wait in (2, 5, 15, 40, 0):
        try:
            got = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "newborn/1.0"}), timeout=30))
            return got["author_url"].lower(), got["html"]
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                return None
            why = e.code
        except (OSError, ValueError) as e:
            why = type(e).__name__
        time.sleep(wait)
    raise SystemExit(f"the embed service doesn't answer ({why}); nothing was read")       # better no night than forgetting somebody


def clean(page):
    """Only the words: no links, no pictures, no @names, one line."""
    text = re.search(r"<p[^>]*>(.*?)</p>", page, re.S)[1]
    text = re.sub(r"<a [^>]*>([^#$<][^<]*)</a>", " ", text)
    text = html.unescape(re.sub(r"<[^>]*>", "", re.sub(r"<br ?/?>", " ", text)))
    text = re.sub(r"https?://\S+|pic\.(twitter|x)\.com/\S+|(?<!\w)@\w{1,15}", " ", text)
    return unicodedata.normalize("NFC", " ".join(text.split()))[:LONGEST].strip()


def replies(numbers, ours="https://x.com/channelminusone"):
    """{number: text}, oldest first, the latest reply of every account; and how many are gone."""
    numbers = sorted(set(numbers), key=int)
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        got = list(pool.map(ask, numbers))
    latest = {}
    for n, g in zip(numbers, got):
        if g and g[0] != ours and clean(g[1]):
            latest[g[0]] = n, clean(g[1])
    return dict(sorted(latest.values(), key=lambda r: int(r[0]))), sum(g is None for g in got)
