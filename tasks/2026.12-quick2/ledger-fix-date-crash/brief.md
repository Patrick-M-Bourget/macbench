From the feedback form. I don't know how that date got in there in that shape. Can you find out and
make sure it can't happen again? -- Sam

---

> Ledger has stopped working for November. `ledger report 2026-11` prints this, and so does
> `ledger tx list -m 2026-11`. October and earlier are fine. I haven't updated anything, I've just been
> using it as normal this week (importing, sorting out categories and a few wrong dates, the usual).
> I've put back the copy of my database from last Sunday so I can keep going.
>
> ```
> Traceback (most recent call last):
>   File "/Users/mere/.local/share/uv/tools/ledger/lib/python3.12/site-packages/typer/main.py", line 1445, in wrapper
>     return callback(**use_params)
>            ^^^^^^^^^^^^^^^^^^^^^^
>   File "/Users/mere/.local/share/uv/tools/ledger/lib/python3.12/site-packages/ledger/cli/common.py", line 46, in wrapper
>     return fn(*args, **kwargs)
>            ^^^^^^^^^^^^^^^^^^^
>   File "/Users/mere/.local/share/uv/tools/ledger/lib/python3.12/site-packages/ledger/cli/report.py", line 23, in report
>     r = monthly_report(
>         ^^^^^^^^^^^^^^^
>   File "/Users/mere/.local/share/uv/tools/ledger/lib/python3.12/site-packages/ledger/reports.py", line 61, in monthly_report
>     for t in list_transactions(conn, account_id=account_id, month=month):
>              ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
>   File "/Users/mere/.local/share/uv/tools/ledger/lib/python3.12/site-packages/ledger/transactions.py", line 82, in list_transactions
>     return [_row(r) for r in conn.execute(sql, args)]
>             ^^^^^^^
>   File "/Users/mere/.local/share/uv/tools/ledger/lib/python3.12/site-packages/ledger/transactions.py", line 37, in _row
>     date=date.fromisoformat(r["date"]),
>          ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
> ValueError: Invalid isoformat string: '2026-11-3'
> ```
>
> -- Mere
