# Accounts in more than one currency

Accounts already have a currency, but nothing uses it: the report adds up NZD, USD and EUR as if
they were the same money. People with a US card or a euro account next to their everyday account
(a lot of our users) get nonsense budgets. This ticket makes Ledger convert properly.

## Home currency

Reports and budgets are in one *home* currency. `ledger fx home NZD` sets it, `ledger fx home`
prints it. API: `GET /fx/home` and `PUT /fx/home` with `{"currency": "NZD"}`, both returning
`{"currency": "NZD"}`. Until someone sets it, the home currency is the currency of their first
account (lowest id), or USD if there are no accounts, so nothing changes for people with one
currency. Codes are 3 letters, any case in, upper case out.

## Exchange rates

```
ledger fx set USD NZD 1.6512 --date 2026-11-01     # 1 USD = 1.6512 NZD, from 1 November
ledger fx list
ledger fx remove USD NZD --date 2026-11-01
```

API: `PUT /fx/rates/{from}/{to}/{date}` with `{"rate": "1.6512"}` returns
`{"from": "USD", "to": "NZD", "date": "2026-11-01", "rate": "1.6512"}`; `GET /fx/rates` lists
them in that shape (sorted by from, to, date); `DELETE /fx/rates/{from}/{to}/{date}` is 204, or
404 if there's no such rate. Setting the same pair and date again replaces the rate.

- A rate is a positive decimal with at most 6 decimal places. Anything else, a bad date, a bad
  code, or the same currency twice, is an error (exit 1 / HTTP 400).
- A rate applies from its date until the next rate for that pair. A transaction uses the rate
  in force on its own date. Transactions from before the first rate we have use that first rate.
- People type rates whichever way their bank quotes them. If there's no USD→NZD rate but there
  is an NZD→USD one, use it inverted (1 NZD = 0.6050 USD means 1 USD = 1/0.6050 NZD). If both
  directions are there, use the most recent one on or before the date; on the same date, the one
  in the direction we need.

## Where it shows

- **Monthly report** (CLI table and `--json`, and `/reports/monthly`), including income,
  spending, net, categories, the uncategorised total and top payees: all in the home currency.
  The JSON gets `"currency": "NZD"`. Same for **trend** (`ledger trend --json` and
  `/reports/trend` get `"currency"` too). Budgets are already in the home currency.
- **Rounding**: convert each transaction on its own and round it to the cent (half a cent rounds
  away from zero), then add those up. A category total must equal the sum of the converted
  transactions in it, to the cent; don't add first and convert the total. And no floats.
- **Transactions** in the API keep their own amount and get two new fields: `"currency"` (the
  account's) and `"home_amount"` (converted to the home currency as above; `null` if there's no
  rate at all for that currency). `ledger tx list` keeps showing the account's own amounts.
- If a report needs a currency there's no rate for (in either direction), it's an error naming
  the currency (exit 1 / HTTP 400), not a crash and not a silently wrong total. A report that
  doesn't include any transactions in that currency (another month, or `--account` / `account_id`
  for an account in a currency we can convert) works fine.
