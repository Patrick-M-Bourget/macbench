Jo parked some test cases in `tests/test_money_formats.py` for amount formats we keep seeing in
bank exports: `12.50 DR` / `12.50 CR` style suffixes and the unicode minus sign that spreadsheets
like to swap in. They're marked TODO (strict xfail) because `parse_money` doesn't handle them yet.

Can you make `parse_money` handle them, and turn them into normal tests? Everything it already
accepts or rejects should stay the same, and the cases in that file that must keep failing should
keep failing.
