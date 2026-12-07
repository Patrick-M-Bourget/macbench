Two of these came in the day after we put out the new build. I've pulled it from the downloads
page for now, so nobody else has upgraded: we just need the upgrade to be right before it goes
back up. Both people kept a copy of their database from before, so don't worry about databases
that already went through the broken upgrade. -- Sam

---

> Hi there, after updating Ledger my November report is wrong. Eating out went from about $25 to
> $15, and the total spent dropped too. I checked with `ledger tx list --payee coffee` and on
> 2 November there's only one COFFEE SUPREME now. There were two (it's on my statement, two
> flat whites, $5.50 each), and Ledger had both before the update. A bakery visit on the 10th is
> gone too. Re-importing my first November statement afterwards put the coffee back, but not the
> bakery visit.
>
> -- Mere

---

> Our joint account had three coffees on the same morning (visitors) and now shows one. Did the
> update delete things?
>
> -- Tom

---

Sam again: background in case it helps. In November Northbank started writing descriptions in
Title Case, so for anyone whose exports overlap, the same transactions came in a second time
("Spotify" next to "SPOTIFY"). The new build matches rows regardless of case and spacing, and
on upgrade it cleans up the copies that already got in. That cleanup has to stay: those people
need their copies gone. But identical rows from one statement are real and must all be kept. If
one statement has two coffees on a day, that's two coffees; if two overlapping statements both
have those two coffees, it's still two, not four; if the later statement has a second bakery
visit that the earlier one didn't have yet, that's two visits. Where a copy goes, keep the one
that was imported first (with its category). After upgrading, importing any of those statements
again must not add anything, and the next overlapping statement should only add what's new.
