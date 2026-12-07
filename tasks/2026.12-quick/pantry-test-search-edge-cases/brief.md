There's a test file, `src/lib/__tests__/searchEdgeCases.test.ts`, with searches people complained
about: typing "creme" doesn't find "Crème Brûlée", and "feta, olives" finds nothing. Those tests are
marked `it.fails` because recipe search doesn't handle them yet.

Please fix the search so they pass and make them ordinary tests. Everything else about search should
work as it does now.
