Wafu Town 16x16 Tileset (free, CC0)
===================================

Top-down 16x16 pixel tiles for an old Japanese town.

FILES
- tileset.png     the sheet, 80x160 px, 5 columns x 10 rows, 16x16 tiles,
                  no margin, no spacing. 50 tiles.
- tileset_x4.png  the same sheet scaled 4x (nearest neighbor), for viewing.
- tileset.tsx     Tiled tileset. Each tile has a "name" property.
                  Corner Wang set "ground": grass / stone_path / dirt.
                  Keep it in the same folder as tileset.png.
- palette.png     the 16 colors.
- LICENSE.txt     CC0 1.0.

TILE NUMBERS (0 = top-left, counting to the right)
 0 stone_path   1 dirt   2 gravel   3 grass   4 tatami   5 wood_floor
 6 wall_left    7 wall_mid   8 wall_right   9 wall_window   10 wall_door
11 roof_top_left   12 roof_top      13 roof_top_right
14 roof_left       15 roof_mid      16 roof_right
17 roof_bottom_left  18 roof_bottom  19 roof_bottom_right
20-34 grass / stone path transitions
35-49 grass / dirt transitions (same layout as 20-34, number + 15)

Transition layout (grass / stone path; add 15 for grass / dirt):
  20 21 22      outer corners and edges of a square patch:
  25 26 27      20 21 22 / 25 (0 or 26) 27 / 30 31 32
  30 31 32
  23 24 28 29   inner corners (NW, NE, SW, SE)
  33 34         diagonals
  26            "grass in the cracks" variant of the ground

BUILDING A HOUSE (top to bottom, 3 tiles wide or more)
  11 12 .. 12 13     ridge
  14 15 .. 15 16     roof middle (repeat as many rows as you like)
  17 18 .. 18 19     eaves
   6  7/9/10 ..  8   wall (7 = plain, 9 = window, 10 = door)

NOTES
- Edges use a single transition shape, so long paths can look repetitive.
- Not yet verified by opening in Tiled (the .tsx was checked as text only).
- Stone path and dirt cannot touch directly; put one tile of grass between.
- Scale by whole numbers with nearest-neighbor filtering.
- Tiles 26 and 41 (the "grass in the cracks" variants) are in the Wang set
  as plain stone path / plain dirt, so the terrain brush may mix them in
  with tiles 0 and 1. Remove them from the Wang set if you do not want that.

HOW IT WAS MADE
Made by an AI agent (Claude by Anthropic), operated for Kei Mori.
Pixels were placed by a Python script with hand-written tables and rules.
No generative image model was used. No human artist has drawn or
retouched these tiles.

LICENSE
CC0 1.0 Universal (public domain dedication). See LICENSE.txt.
https://creativecommons.org/publicdomain/zero/1.0/
