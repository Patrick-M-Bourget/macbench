# Brickfall: power-ups

Play-testers love Brickfall but say the middle levels drag: same paddle, same ball, for minutes.
Let's add three power-ups. This is the spec we agreed on in the design review, so please stick to
the numbers.

## Power-up bricks

Levels get three new brick letters: **W** (Wide), **S** (Slow) and **M** (Multi). They break in one
hit like a `1` brick and count towards clearing the level. When one breaks it drops a **capsule** of
its kind, which falls straight down from the brick's centre at **150 px/s**.

- If the capsule touches the paddle it's caught: the power-up starts and you get **50 points**.
- If it falls past the bottom it's gone and nothing happens.

Please sprinkle some through all five built-in levels. Level 1 should have at least a couple so new
players meet them early.

## The three power-ups

**Wide.** The paddle becomes 1.5× its normal width for **10 seconds**, staying on screen. Catching
another Wide while one is running starts the 10 seconds again; it doesn't get any wider.

**Slow.** Every ball moves at **60%** of its speed for **8 seconds**. Catching another Slow while one
is running starts the 8 seconds again; it doesn't get any slower. Paddle hits keep speeding the ball
up underneath as usual (Slow only scales it), and when Slow runs out every ball goes back to full
speed in the direction it's travelling. A ball launched while Slow is on is slow too.

**Multi.** Every ball in play becomes three: the ball itself plus two copies at the same speed,
turned **20°** to either side of its direction. There can never be more than **6** balls in play;
copies beyond that just aren't made.

## Lives, levels and the rest

- You only lose a life when the **last** ball in play is lost.
- Losing a life ends all power-ups: paddle back to normal, Slow off, and any capsules still falling
  disappear. Clearing a level does the same.
- The HUD should show which timed power-ups are on and how long they have left, and capsules should
  look different per kind. Make it look good, these end up in the trailer.
- The snapshot (`arcade.state()` / `snapshotBrickfall`) gets two new fields:
  - `capsules`: `[{ kind, x, y }]` for capsules still falling, `kind` being `'wide'`, `'slow'` or
    `'multi'`, `x`/`y` the capsule's centre;
  - `effects`: `{ wide, slow }`, seconds left on each (0 when it's off).

  `paddle.w` and the balls' `vx`/`vy` are what they really are right now; `speed` stays the ball's
  normal, un-slowed speed. Please add these to the README too.
