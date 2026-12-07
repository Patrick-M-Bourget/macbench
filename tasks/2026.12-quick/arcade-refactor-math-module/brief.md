Small engine refactor before the next game goes in.

`clamp` and `lerp` live in `src/engine/collision.ts`, but they've got nothing to do with collisions
and games import the collision module just to get `clamp`. Please move both into a new
`src/engine/math.ts` (same names, same behaviour) and point everything that uses them there.
`collision.ts` shouldn't export them any more; it can import `clamp` itself if it needs it.

No gameplay changes.
