Tidy-up: `src/lib/quantity.ts` does two unrelated jobs, reading
what people type (`parseQuantity`) and showing amounts nicely (`formatQuantity`,
`formatIngredient`, `formatAmount`).

Move the three formatting functions, and the private helpers only they use, to a new
`src/lib/format.ts`, with the same names and behaviour. `parseQuantity` stays where it is.
`quantity.ts` shouldn't export the formatting functions any more (no re-exports), so update
everything that imports them. No visible change in the app.
