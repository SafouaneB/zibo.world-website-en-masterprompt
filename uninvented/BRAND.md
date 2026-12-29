# The UNINVENTED standard

Every film is a premium technology commercial for something that cannot exist. This is permanent. Fewer, better films: never lower the picture to publish more often.

## Checked by the code

`python -m uninvented brand` lists where each film stands. `render` refuses a new film whose plan breaks a rule, and `package` marks it "check failed" if the finished file does.

| Rule | Measured as |
|---|---|
| Show the impossible function immediately | `reveal` is 2 seconds or less |
| Human interaction whenever feasible | a shot has `"human": true`, or `no_human` says why not |
| Alternate macro and everyday life | both a `macro` shot and an `everyday` shot; never three shots of one kind in a row |
| No repetitive studio compositions | a studio fills at most half of the film |
| Minimal, readable English type | at most 6 words a line, one title |
| Fictional disclosure | on screen in every frame, and in the captions |
| Native 1080x1920 | every rendered frame is that size, none enlarged |
| 12 to 20 seconds, satisfying ending | length, and a closing shot of at least 2 seconds |
| €0 | the budget guard in `budget.py` |

A concept lists its shots so this can be checked:

    "reveal": 0.4,
    "shots": [
      {"at": 0, "kind": "macro", "place": "kitchen", "human": true},
      {"at": 2.5, "kind": "everyday", "place": "kitchen"}
    ]

`kind` is `macro` (detail), `product` (the whole object) or `everyday` (the object in someone's real surroundings). `place` is `studio` or a real place.

The labels are written by whoever plans the film. The code trusts them, so the review below must confirm them.

## Checked by eye, before a film is called finished

Watch the finished file in full, then look at stills of every shot at full size.

- Could a still pass for a photograph? Look at contact shadows, reflections, edges of glass, and scale.
- Do water, smoke, light and weight behave as they would in the world?
- With the sound off, does the first second make you want the second one?
- Is there one clear feeling: wonder, relief, longing, amusement?
- Does the ending resolve the first shot?
- Is it set somewhere, and framed in a way, that the previous film was not?
- Flicker, popping, clipped type, sound that arrives late?
- Does anything flash? Never more than three times in one second: it can trigger seizures.

If something fails, fix it or hold the film back.
