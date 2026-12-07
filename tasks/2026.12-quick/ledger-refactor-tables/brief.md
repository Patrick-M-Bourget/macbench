Refactor, no behaviour change.

We have two copies of the plain-text table code: `table()` in `cli/common.py`, used by the CLI
commands, and `_table()` in `render.py`, used by the report and trend output. They do the same
thing with slightly different arguments and they will drift apart.

- Move `table` to a new module, `ledger/tables.py`, keeping its signature
  (`table(headers, rows, right=...)`, returns the table as a string).
- Make `render.py` use it and delete `_table`. The CLI commands should get it from the new module
  too; `cli/common.py` shouldn't have its own copy any more.
- Every command's output must stay exactly the same, spacing included.
