# New game: Orchard

We want a fourth game in the arcade, something calmer that younger players can pick up in seconds.
Here's the design. Build it on our engine like the other three, so it gets the title screen, game
over, seeds, the test hook and high scores the same way. The look is up to you, but it should sit
nicely next to the others (shared palette, readable HUD) and be something we'd be happy to put in a
screenshot.

## Where it lives

- Game id `orchard`, title **Orchard**, page `/play/orchard`.
- On the menu like the other games: its card with a **Play Orchard** link and its high-score table.

## How it plays

- The playfield is 480 × 640 like the others. It has **five lanes** of equal width, numbered 0 to 4
  from left to right, under a row of trees.
- Things fall out of the trees, straight down a lane: **apples**, **golden apples** and **wasps**.
  They come one at a time, never closer together than 0.45 s (about 0.9 s apart at the start of
  the harvest, closing to 0.45 s by the end). Everything on screen falls at the same speed, which
  rises steadily from **180 px/s** at the start of the harvest to **320 px/s** by the end. Which
  lane and which kind come from the game's seeded randomness: about one thing in five is a wasp
  and about one in twelve a golden apple.
- The player has a **basket** at the bottom. It starts in the middle lane (2). **←** and **→** move
  it one lane per press; holding a key down doesn't keep moving it. It can't leave the orchard.
- The moment a falling thing's centre reaches **y = 560** (the basket line), it's decided: it's
  **caught** if the basket is in its lane, otherwise it's **missed**. Either way it's done and gone.

## Scoring

- Catching an apple is worth **10**, a golden apple **50**, times the combo multiplier.
- The combo is how many apples (of either kind) you've caught in a row. The multiplier is ×1,
  becomes **×2 once you've caught 5 in a row** (so the 6th counts double) and **×3 once you've
  caught 10 in a row**. Missing an apple or catching a wasp resets the combo to 0. A wasp that
  falls past doesn't affect it.

## Winning and losing

- You start with **3 lives**. Catching a wasp costs one. At 0 lives the game is lost straight away.
- A harvest is **60** things. Once all 60 have been caught or missed and you still have a life,
  you've won.

## Snapshot and the test hook

Like the other games, the same seed and the same key presses must always give the same game.
`arcade.state()` for Orchard has, besides `score` and `status` (`'playing'`, `'won'`, `'lost'`):

| field | |
|---|---|
| `lives` | lives left |
| `basket` | the basket's lane, 0–4 |
| `streak` | apples caught in a row right now |
| `multiplier` | what the next apple would be multiplied by: 1, 2 or 3 |
| `dropped` | how many of the 60 have been caught or missed so far |
| `items` | `[{ lane, y, kind }]` for the things still falling (not yet caught or missed); `y` is the centre in px from the top of the canvas, `kind` is `'apple'`, `'golden'` or `'wasp'` |

Please add Orchard to the README with the others.
