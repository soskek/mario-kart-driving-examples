# Recomputing the controls from two Mario Kart runs

[日本語](README.md)

These are two excerpts from the drivers I used in Time Trials on Moo Moo Meadows. Each starts with measurements from a recorded run, after image processing. You can run them without a console or a capture card.

## Run the checks

With [uv](https://docs.astral.sh/uv/), run the command below from this directory. If you already have Python and NumPy, `python check.py` works too.

```sh
uv run --no-project --with numpy python check.py
```

[check.py](check.py) recomputes the controls and compares each decision with what the Mac sent to the console. Only the checker reads `sent_lx` and `sent_buttons`. The horizontal stick ranges from 0 at full left through 128 at center to 255 at full right.

## Jumping by the tree

[tree.py](tree.py) covers the approach and jump in the **2:09.657** run. The minimap was hidden. The scenery tracker matched the view ahead to a recording of an earlier lap divided into 900 equal parts. We start with its position estimates.

1. At the bottom of the hill the driver measures how far the view has shifted sideways. It solves a linear regression equation for the total left input needed to pass to the right of the cow, then divides that input over 13 updates starting at point 292.
2. The driver centers the stick, holds R and presses L to use a Mushroom. As the tree approaches, it gets the results of matching the current view to six crops from an earlier successful jump.
3. `takeoff_point` combines up to four recent matches. With at least two good matches, it can advance the kart’s estimated position to 350 as soon as it’s within 0.135 seconds of the original takeoff. That releases R. If the matches are unreliable, it falls back to the position estimate.

Look for these two lines in the output.

```text
lap 1, step 59, tracker at 348.12  A
lap 1, step 69, tracker at 367.52  AR
```

At step 59, the estimated time to takeoff was about 0.12 seconds. That’s why the controller advanced the position to 350. It pressed R again at point 367, ten updates or about half a second later on this run. It never checked for contact with the tree.

In [tree.csv](data/tree.csv), `point` is the position before the takeoff adjustment and `dx` is the sideways offset at the bottom of the hill. The tree matcher reports time relative to the earlier release of R in 50 ms units (`tick`), horizontal offset (`shift`) and similarity (`quality`). [tree.json](data/tree.json) contains the parameters used for this run. After the first successful jump, the regression was refit on six approaches.

## Steering by minimap

[minimap.py](minimap.py) covers the **2:15.972** run. [path1.csv](data/path1.csv) and [path2.csv](data/path2.csv) contain the kart’s minimap coordinates from two of my time trials.

`fit` pairs each position with the one 22 samples (1.1 seconds) later. Filtering out very short and very long moves leaves 5,466 pairs. For each grid point we average the destinations, giving more weight to samples that started nearby. During a run we interpolate between the four surrounding grid points.

`Driver.steer` measures the angle between the recent direction of travel and the direction to the target. Steering is a weighted average of the minimap command (85%) and the imitation model’s prediction (15%). When the driver lacks a reliable heading or target it uses the prediction alone. In [minimap.csv](data/minimap.csv), `x,y` are the detected coordinates and `net_lx` is the model prediction.

## Scope

The checker compares 2,923 horizontal stick commands for the minimap run and 75 stick and button commands per lap (225 total) for the shortcut. I cleaned up the original code and omitted branches unused on these runs. The examples exclude vision, neural inference and landing control. If you change a steering command, the next observation still comes from the recording. This experiment can’t tell you how that change would affect the lap time.
