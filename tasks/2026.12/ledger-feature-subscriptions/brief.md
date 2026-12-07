## Feature request: show me my subscriptions

I just found out I've been paying for two streaming services I forgot about. I'd love Ledger
to list everything that charges me roughly once a month, what it costs, and when the next
charge should land.

### How I'd use it

```
ledger subscriptions                       # as of today
ledger subscriptions --as-of 2026-12-01    # pretend today is 1 Dec 2026
ledger subscriptions --account Everyday    # just one account
ledger subscriptions --json
```

and the same from the API: `GET /subscriptions?as_of=2026-12-01&account_id=1` (both optional).

The JSON (from `--json` and from the API, same shape) should look like:

```json
{
  "as_of": "2026-12-01",
  "subscriptions": [
    {"payee": "NETFLIX.COM", "amount": "17.99", "last_charged": "2026-11-04",
     "next_expected": "2026-12-04", "charges": 5}
  ],
  "monthly_total": "17.99"
}
```

`amount` is the latest charge (positive, like the reports), `charges` is how many charges made
it count as a subscription, `monthly_total` adds up the `amount`s. Biggest amount first; if two
cost the same, alphabetical by payee. The table version can look however you like, as long as
it shows the payee, amount and next expected date (as yyyy-mm-dd).

### What counts as a subscription

I thought about this a bit. Real subscriptions wobble (billing on the 31st, a price going up
a little), so:

- Only money going out, grouped by payee (the cleaned-up payee name you see in `ledger tx list`).
- Only charges on or before the as-of date count.
- Start from the payee's most recent charge and walk backwards one charge at a time. The
  earlier charge is part of the same subscription if it was **26 to 35 days** before the later
  one (inclusive) **and** its amount is within **10%** of the most recent charge's amount.
  Stop at the first charge that doesn't fit.
- **3 or more** charges in that chain = a subscription.
- If the most recent charge is **more than 45 days** before the as-of date, I've probably
  cancelled it, so leave it out.
- Next expected = one calendar month after the last charge, same day of the month, or the last
  day of the month when that month is shorter (last charged 31 January → 28 February, or 29th in
  a leap year).

A bad `--as-of` date should be an error, not a crash.
