# Driving in Mario Kart World

[日本語](README.md) · [Building an AI Driver for Mario Kart World](https://soskek.github.io/blog/posts/mario-kart-world/en/) (blog)

These two examples come from my AI drivers for Time Trials on Moo Moo Meadows. One steers using the minimap. The other takes a shortcut by jumping off a tree to clear a fence.

During each run, the driver read the kart’s position and other cues from the game screen and chose controller inputs 20 times a second. I saved those observations in CSV files, so you can reproduce the steering and button presses with just Python and NumPy.

## Run the examples

Download the repository and run this command from its root with [uv](https://docs.astral.sh/uv/). If you already have NumPy installed, you can also run `python check.py`.

```sh
uv run --no-project --with numpy python check.py
```

[check.py](check.py) reads the CSV files one row at a time, computes the controls and compares them with the inputs sent to the Switch 2 at that instant.

## Steering by minimap

In [minimap.py](minimap.py), `fit` uses the paths from two of my time trials ([first run](data/path1.csv), [second run](data/path2.csv)) to estimate where to aim using kernel regression. For each point on the map, it looks at the times I drove nearby and averages my positions 1.1 seconds later. Closer passes get more weight.

`Driver.steer` estimates the kart’s heading from its recent movement and steers toward the target. When both estimates are reliable, the horizontal stick position is a weighted average of this steering command (85%) and the imitation model’s prediction (15%).

In [minimap.csv](data/minimap.csv), `x` and `y` are the kart’s minimap coordinates, `net_lx` is the model’s prediction and `sent_lx` is the stick position sent to the console.

## Jumping off the tree

[tree.py](tree.py) comes from a run with the minimap hidden. The driver had a reference image for each of 900 equally spaced points along an earlier lap. It compared the view ahead with these images to estimate its position on the course.

At the bottom of the hill, `TreeJump.drive` uses the sideways shift in the view to work out how hard to steer left toward the tree. As the kart approaches the tree, the driver uses a second comparison, this time with footage of a successful jump, to time the release of R. [tree.csv](data/tree.csv) contains the results of both image comparisons. [tree.json](data/tree.json) holds the steering and jump parameters.

The script prints a line whenever the buttons change. Here’s the jump on lap one.

```text
  lap 1, step 50, tracker at 339.54  AR
  lap 1, step 59, tracker at 348.12  A
  lap 1, step 69, tracker at 367.52  AR
```

The number after `tracker at` is the estimated position on the course. The last column shows which buttons are held down. The driver keeps A pressed to accelerate, releases R to jump, then presses R again about half a second later to do a trick off the tree.
