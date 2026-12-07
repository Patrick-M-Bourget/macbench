# Support Harbour Bank exports, and stop making me pick the format

Two related asks from the same user thread, so one ticket.

## 1. Harbour Bank

Several people bank with Harbour Bank and can't import their statements. Here's an export one
of them sent us (numbers changed). Their file has Windows line endings, if that matters.

```
Harbour Bank
Account name:,Everyday Saver
Account number:,12-3456-0789012-00
Statement period:,01 Nov 2026 to 30 Nov 2026

Date,Transaction details,Debit,Credit,Balance
,Opening balance,,,"1,270.44"
01 Nov 2026,SALARY ACME WIDGETS LTD,,"3,850.00","5,120.44"
01 Nov 2026,"RENT PAYMENT, HARBOURVIEW PROPERTY","1,650.00",,"3,470.44"
02 Nov 2026,COUNTDOWN METRO WELLINGTON 4821,23.40,,"3,447.04"
04 Nov 2026,NETFLIX.COM 866-579-7172,17.99,,"3,429.05"
09 Nov 2026,UBER *TRIP HELP.UBER.COM,18.40,,"3,410.65"
12 Nov 2026,PAK N SAVE KILBIRNIE,86.13,,"3,324.52"
18 Nov 2026,WAREHOUSE STATIONERY,19.99,,"3,304.53"
18 Nov 2026,WAREHOUSE STATIONERY REFUND,,19.99,"3,324.52"
22 Nov 2026,TRANSFER FROM J SMITH,,50.00,"3,374.52"
30 Nov 2026,INTEREST,,0.42,"3,374.94"
,Closing balance,,,"3,374.94"
```

Things we know about it:

- The lines above the `Date,...` header are account info. How many there are depends on the
  account type (a credit card export has more, some have none), so don't count on four.
- Money out is in **Debit**, money in is in **Credit**, both written as positive numbers, with a
  comma for thousands.
- Dates are day, short month name, year: `02 Nov 2026`.
- The opening and closing balance lines aren't transactions. The Balance column is ignored, as it
  is for the other banks.

It should be the `harbour` format (`ledger import FILE -a ACCOUNT --format harbour`, and
`format=harbour` in the API), and otherwise behave like the other two banks: payees cleaned up the
same way, rules applied, re-importing doesn't duplicate.

## 2. Work out the format by itself

Everyone gets `--format` wrong at least once. Make it optional:

- `ledger import FILE --account Everyday` with no `--format` works out which bank the file is
  from by looking at its contents (not the file name), for all three banks. Same for the API:
  `POST /accounts/{id}/import` without `format`.
- If it can't tell, it's an error that says so (exit code 1 / HTTP 400) and nothing is imported.
- If `--format` / `format` is given, use exactly that format, as today: a Harbour file imported
  with `--format coastal` is still an error, not quietly detected.
- The API response should say which format was used: add `"format": "harbour"` (or `northbank`,
  `coastal`) next to `added` and `skipped`.
