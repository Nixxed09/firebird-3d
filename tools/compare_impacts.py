"""Measure local contrast changes in a frozen -Scenario impacts capture."""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def read_frame(folder, label):
    with Image.open(folder / (label + ".png")) as image:
        return np.asarray(image.convert("RGB"), dtype=np.int16)


def measure(clean, settled):
    # Aim is locked to the chest. Compare a small patch against its immediate
    # surround on the same subject. Subtract the common exposure shift first.
    if clean.shape != settled.shape:
        raise ValueError("camera resolution changed between shots")
    h, w = clean.shape[:2]
    y, x = np.ogrid[:h, :w]
    r2 = ((y - h / 2) ** 2 + (x - w / 2) ** 2) / h**2
    center = r2 < .09**2
    surround = (r2 > .12**2) & (r2 < .20**2)
    diff = settled - clean
    change = np.abs(diff - np.median(diff[surround], axis=0)).max(axis=2)
    # Count strong changes only. Grain and temporal antialiasing can move
    # several levels even on a stationary surface.
    return tuple(float((change[mask] >= 20).mean()) for mask in (center, surround))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    args = parser.parse_args()
    ok = True
    for name in ("coat", "hound"):
        clean, contact, settled = [read_frame(args.capture, name + suffix) for suffix in
                                    ("-1-clean", "-2-contact", "-3-settled")]
        # A lasting mark alone must not stand in for the contact burst.
        burst, _ = measure(contact, settled)
        patch, background = measure(clean, settled)
        visible = patch > background + .01
        print(f"{name} transient {burst:.2%}, settled {patch:.2%}, surround {background:.2%}, "
              f"burst {'visible' if burst > .003 else 'unclear'}, "
              f"mark {'visible' if visible else 'unclear'}")
        ok &= visible and burst > .003
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
