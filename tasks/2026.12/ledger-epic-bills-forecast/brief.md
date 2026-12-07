# Epic: will I make it to payday?

The question we hear most is "can I afford this before payday?". Ledger knows what happened,
but not what's coming: rent, power, phone, insurance. This epic adds bills, tells you which ones
have been paid, learns your real account balance and forecasts it forward. Four milestones, each
usable on its own; please land them in order. Everything goes in the core with the CLI and the
API as thin layers on top, like the rest of Ledger.

## 1. Bills

A bill is a fixed amount that leaves one account on the same day every month.

```
ledger bill add Rent 1650 --day 1 --account Everyday --match "rent payment"
ledger bill add Phone 45 --day 24 --account Everyday          # matches payees containing "PHONE"
ledger bill list
ledger bill remove Rent
```

- The name is unique, ignoring case. The amount is positive (it's money out) and parsed like
  every other amount. `--day` is 1 to 31; in a month without that day the bill is due on the
  last day of the month (day 31 is due 30 November, 28 or 29 February).
- `--match` is a payee pattern that works exactly like a rule's pattern. Left out, it's the
  bill's name.
- API: `GET /bills` returns a list sorted by day then name, each
  `{"id": 1, "name": "Rent", "amount": "1650.00", "day": 1, "account_id": 1, "account": "Everyday", "match": "rent payment"}`.
  `POST /bills` takes `name`, `amount`, `day`, `account_id` and optional `match` and returns the
  bill (201). `DELETE /bills/{id}` (204, 404 if unknown).
- Mistakes (duplicate name, bad amount or day, unknown account) are the usual errors: exit 1 /
  HTTP 400, or 404 for an unknown account.

## 2. Paid or not

`ledger bill status --month 2026-11 [--as-of 2026-11-20] [--json]` and
`GET /bills/status?month=2026-11&as_of=2026-11-20`. Both default to today; the JSON is the same:

```json
{"month": "2026-11", "as_of": "2026-11-20",
 "bills": [{"name": "Rent", "amount": "1650.00", "due": "2026-11-01", "status": "paid",
            "paid_on": "2026-11-01", "paid_amount": "1650.00", "transaction_id": 2}, ...]}
```

Bills are listed by due date, then name. A bill is **paid** by a transaction that:
- is money out of the bill's account,
- has a payee the bill's pattern matches,
- is dated from 5 days before to 5 days after the due date (inclusive; that can be in the
  month before or after),
- and whose size is within 10% of the bill's amount, either way (inclusive).

If several transactions qualify, the one dated closest to the due date pays it (a tie goes to
the earlier date, then the lower id). One transaction can only pay one bill: work through the
month's bills in the order they're listed, skipping transactions an earlier bill already took.
Transactions after `as_of` don't count yet. An unpaid bill is **upcoming** while `as_of` is no
more than 5 days past its due date, and **missed** after that. For unpaid bills `paid_on`,
`paid_amount` and `transaction_id` are `null`. The table version shows each bill's name, due
date and status.

## 3. Real balances

Imports only tell us movements, so people tell us their balance once and we work out the rest:

```
ledger account balance Everyday --set 2681.43 --as-of 2026-11-30   # balance at the end of 30 Nov
ledger account balance Everyday --on 2026-11-15                    # what was it at the end of 15 Nov?
```

API: `PUT /accounts/{id}/balance` with `{"amount": "2681.43", "as_of": "2026-11-30"}`, and
`GET /accounts/{id}/balance?on=2026-11-15` (default today), both returning
`{"account_id": 1, "on": "2026-11-15", "balance": "2937.81"}` (for the PUT, `on` is the as-of
date). Setting it again replaces the old one. The balance at the end of any day is the known
balance moved by the account's transactions between the two dates, backwards or forwards
(transactions on the known day itself are already in it). Asking before one has been set is an
error (exit 1 / 400).

## 4. Forecast

`ledger forecast --account Everyday --days 30 [--as-of 2026-11-29] [--json]` and
`GET /forecast?account_id=1&days=30&as_of=2026-11-29` (`days` defaults to 30, `as_of` to today):

```json
{"account": "Everyday", "as_of": "2026-11-29", "start_balance": "2681.43",
 "events": [{"date": "2026-12-01", "bill": "Rent", "amount": "-1650.00", "balance": "1031.43"}, ...],
 "end_balance": "...", "lowest_balance": "...", "lowest_on": "2026-12-15"}
```

- Start from the account's balance at the end of `as_of`.
- Every bill of that account falling due after `as_of` and up to `as_of + days` (inclusive) is an
  event, once per month it falls due in. Events are in date order, then by name, each with the
  running balance after it.
- A bill that's already been paid doesn't come off again. If December's rent went out early on
  28 November and `as_of` is the 29th, the 1 December rent is not in the forecast. Use the same
  matching as milestone 2, with transactions up to `as_of`.
- `lowest_balance` / `lowest_on` is the lowest point, including the start (when the start is
  the lowest, `lowest_on` is `as_of`; on a tie, the earlier date).
- The text version lists the events and ends with a warning line containing the words "below
  zero" and the date when the balance would drop below zero.
