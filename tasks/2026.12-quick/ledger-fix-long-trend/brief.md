`ledger trend` breaks for longer periods

I wanted two years of spending to compare with last Christmas:

    $ ledger trend --to 2026-11 --months 24
    error: month should look like 2026-11, got '2025-00'

`--months 12` works. `--to 2027-02 --months 18` fails the same way (`got '2026--3'`), and so does
`GET /reports/trend?months=24`. It used to let me go back up to three years. This was fine a few
weeks ago.
