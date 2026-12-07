**Overlapping statements are importing twice**

I download my Northbank CSV every couple of weeks and the date ranges usually overlap by a
few days. Since I updated last week, the overlapping days end up in the ledger twice.

What I did:

1. imported the export covering 1–15 November
2. imported the next one, covering 8–30 November

Now everything from 8–15 November is there twice (`ledger tx list --month 2026-11` shows two
of each), and the November report says I spent way more than I did. The import said
"Imported 6 transactions", but only 2 of them were actually new.

Re-importing the exact same file is fine: it correctly says everything was already imported.
Same problem on my partner's Coastal account. Two coffees on the same day should still both
be there, that part used to work.
