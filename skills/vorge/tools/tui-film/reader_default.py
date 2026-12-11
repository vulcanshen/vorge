"""The neutral way to read an app's screen, used when handoff.json gives no spec.reader. It knows nothing of the
app's own conventions: every box whose four corners are on the screen is just a box. No box gets a panel number,
and none is told apart as a popup or a toast, so the cues cannot ask for panel:N, popup, toast or @N (layout.find
stops and says a reader is needed). The boxes still bound a row: a row: or rows: spec inside a box spans the box.

A series' reader has the same two functions:
  classify(boxes, grid)       → (panels, others): panels with "n" (their number); the other boxes with "toast"
  tiles(panels, cols, rows)   → True when the panels make a whole layout
"""


def classify(boxes, grid):
    return [], [{**b, "toast": False} for b in boxes]


def tiles(panels, cols, rows):
    return False
