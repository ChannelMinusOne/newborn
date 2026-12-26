# Rules

Written before the first reply. If we have to change one, the change stays visible in the history of this file.

**Birth.** Its random numbers are made from the public random number that [drand](https://docs.drand.love) draws at exactly 00:00:00 UTC on January 1, 2027, round 35,319,412. Nobody can know that number earlier and we can't choose it. `birth.py` turns it into the numbers the model starts with. The programs and the settings are older than that moment; the settings were chosen on replies we made up and on sentences from Tatoeba (`try/`).

**What it has read.** Nothing, except the replies directly under the birth post. No other text, no dictionary, no other model. It isn't even given an alphabet: it gets the numbers for a letter when somebody uses that letter. Our own replies don't count.

**Every night** it goes back to the moment it was born and reads all the replies again, each of them equally often. The more there are, the longer it reads. On the first day it does this more often.

**Forgetting.** A reply that has been deleted by then is not read. The model of that night has never seen it, and it is gone from the page too. We keep no copies of replies or of earlier models. What we have posted about earlier nights stays up.

**One reply per account.** If there are more, the latest one counts.

**What we leave out**, and we publish how many replies that was, reason by reason:
- insults, threats, hate and sexual content
- private details of people: addresses, phone numbers, full names of people who aren't public figures
- advertising, and replies that are only a link or a picture (it can't open either)

It joins pieces of what it has read, so harmless replies can end up as an ugly word. The page skips such sentences. The list is in the repository as fingerprints only (`rude.py`).

Links and @names are cut out of the replies we do take, line breaks become spaces, and of a very long reply it reads the first 280 characters. Nothing else is changed: spelling, emoji and language stay as they are.

**What yours did.** Every night we also grow it once without each reply, from the same random numbers, in the same reading order and for just as long, and compare what the two say in thousands of tries. What it does more often with your reply than without it is your doing, if the difference is larger than what chance does.

**The twin** has the same random numbers and has read nothing.

**The name.** On January 8, after that night's reading, we give it `my name is ` and let it finish 1,000 times. The first word is the name it said; Gary and gary are the same name. The name it says most often is its name, and we publish the whole count. If that name falls under what we leave out, the next one is taken.
