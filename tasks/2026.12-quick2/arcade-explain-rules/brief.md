I'm writing the "How to play" page and a little FAQ for the speedrun crowd, and I want the numbers to
be exactly what the games do, not what I remember from the design doc. Could you work them out from the
code (or by running it) and put them in `ANSWERS.json` at the root of the repo? One JSON object with these
keys, numbers as JSON numbers. No changes to the games, please. -- Alex

Coil
- `coil_start_length`: how many cells long the snake is at the start.
- `coil_start_head`: the head's starting cell as `{"x": ..., "y": ...}` (grid cells, counted from 0
  at the top left of the grid).
- `coil_fruit_to_top_speed`: how many fruit you have to eat before the snake is moving as fast as it
  ever gets.

Brickfall
- `brickfall_level5_start_speed`: the ball's speed in px/s when level 5 starts.
- `brickfall_hits_to_top_speed`: on level 1, without losing a ball, how many paddle hits until the ball is
  at its top speed.
- `brickfall_level4_bricks`: how many bricks you have to break to clear level 4.
- `brickfall_level4_points`: the points you earn on level 4 from its start until it's cleared, level bonus
  included.

Drift
- `drift_score`: the final score of a run that lasts 12.5 seconds, catches 2 stars, and fires one
  pulse that clears 3 rocks.
- `drift_rock_gap_at_30s`: the number of seconds between new rocks 30 seconds into a run.
- `drift_fastest_rocks_from`: how many seconds into a run the rocks reach their fastest rate.
- `drift_all_pulses_back`: you fire all three pulses within a second of each other and then don't fire
  again. Roughly how many seconds until you have all three again (to the nearest second)?

General
- `highscores_kept`: how many runs each game's high-score table keeps.
- `fire_keys`: the keys that fire / launch / pulse, as a list of `KeyboardEvent.code` values.
