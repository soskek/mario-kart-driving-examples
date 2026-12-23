"""Compare offline decisions against sent inputs. The drivers never see those inputs."""
import csv
import json
from itertools import groupby
from pathlib import Path

import numpy as np

from minimap import Driver, fit
from tree import TreeJump

DATA = Path(__file__).resolve().parent / "data"


def check_minimap():
    paths = [np.loadtxt(DATA / f"path{i}.csv", delimiter=",", skiprows=1) for i in (1, 2)]
    targets, mass, count = fit(paths)
    driver = Driver(targets, mass)
    with (DATA / "minimap.csv").open() as f:
        for n, row in enumerate(csv.DictReader(f), 1):
            position = np.array([float(row["x"]), float(row["y"])]) if row["x"] else None
            actual = driver.steer(position, int(row["net_lx"]))
            expected = int(row["sent_lx"])
            if actual != expected:
                raise ValueError(f"Minimap step {n}: computed {actual}, sent {expected}")
    if (count, n) != (5466, 2923):
        raise ValueError("Incomplete minimap example")
    print(f"Minimap: {count} pairs, all {n} stick commands matched.")


def check_tree():
    params = json.loads((DATA / "tree.json").read_text())
    counts = []
    with (DATA / "tree.csv").open() as f:
        for lap, rows in groupby(csv.DictReader(f), key=lambda r: r["lap"]):
            driver = TreeJump(params)
            count = 0
            previous = ""
            for row in rows:
                point = float(row["point"])
                dx = float(row["dx"]) if row["dx"] else None
                match = tuple(float(row[k]) for k in ("tick", "shift", "quality")) if row["tick"] else None
                actual = driver.drive(point, dx, match)
                expected = (int(row["sent_lx"]), row["sent_buttons"]) if row["sent_lx"] else None
                if actual != expected:
                    raise ValueError(f"Lap {lap}, point {point}: computed {actual}, sent {expected}")
                if actual is not None:
                    count += 1
                    if actual[1] != previous:
                        print(f"  lap {lap}, step {count:2d}, tracker at {point:6.2f}  {actual[1]}")
                    previous = actual[1]
            counts.append(count)
    if counts != [75, 75, 75]:
        raise ValueError("Incomplete jump example")
    print(f"Tree: all {sum(counts)} stick and button commands matched.")


if __name__ == "__main__":
    check_minimap()
    check_tree()
