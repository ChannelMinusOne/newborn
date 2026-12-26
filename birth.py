"""Writes birth.json: the public random number it was born from, and what came of it.

drand is a public service that publishes a new random number every three seconds. Many organisations draw it together,
so none of them can know it early or choose it. Round 35,319,412 is due at exactly 00:00:00 UTC on January 1, 2027.
"""
import hashlib
import json
import sys
import time
import urllib.request

import grow

CHAIN, FIRST, EVERY = "52db9ba70e0cc0f6eaf7803dd07447a1f5477735fd3f661792ba94600c84e971", 1692803367, 3
MIDNIGHT = 1798761600                                             # January 1, 2027, 00:00:00 UTC
SOURCES = "https://api.drand.sh", "https://api2.drand.sh", "https://api3.drand.sh", "https://drand.cloudflare.com"


def round_at(moment):
    return (moment - FIRST + EVERY - 1) // EVERY + 1


def draw(number):
    for source in SOURCES * 5:
        try:
            ask = urllib.request.Request(f"{source}/{CHAIN}/public/{number}", headers={"User-Agent": "newborn/1.0"})
            got = json.load(urllib.request.urlopen(ask, timeout=20))
        except OSError as e:
            print(source, e)
            time.sleep(3)
            continue
        assert got["round"] == number and hashlib.sha256(bytes.fromhex(got["signature"])).hexdigest() == got["randomness"]
        return got
    sys.exit("no answer")


if __name__ == "__main__":
    moment = int(sys.argv[1]) if len(sys.argv) > 1 else MIDNIGHT
    time.sleep(max(0, moment - time.time()))
    got = draw(round_at(moment))
    m = grow.born(got["randomness"])
    told = hashlib.sha256(b"".join(m[k].astype("<f4").tobytes() for k in sorted(m) if k != "letters")).hexdigest()
    with open(sys.argv[2] if len(sys.argv) > 2 else "birth.json", "w", newline="\n") as f:
        json.dump({"born": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(FIRST + EVERY * (got["round"] - 1))), "drand round": got["round"],
                   "beacon": got["randomness"], "signature": got["signature"], "random numbers": grow.weight(m), "sha256 of them": told}, f, indent=1)
        f.write("\n")
