"""Where everything stands, measured off the 1883 painting (Alte Nationalgalerie, Berlin).

The horizon in the painting is 600 px down a 1500 px wide scan. Anything that touches
the water therefore tells you how far away it is: distance = eye height * focal / (px below horizon).
World: x right, y up, z towards the viewer, metres. Water is y = 0.
"""
EYE = (0.0, 2.9, 70.0)
FOCAL, HORIZON, CENTRE = 1608.0, 600.0, 750.0     # pixels, on a 1500 px wide scan

def from_painting(px, py, d):
    """A pixel at a known distance -> world point."""
    return ((px - CENTRE) * d / FOCAL, EYE[1] + (HORIZON - py) * d / FOCAL, EYE[2] - d)

def distance_of_waterline(py):
    return EYE[1] * FOCAL / (py - HORIZON)

# ---- the rock, seen from above -------------------------------------------------------
CLIFF = [(-16.6, 9.5), (-15.4, 2), (-15.2, -12), (-15.0, -34), (-14.2, -55), (-10, -67), (0, -70), (10, -67),
         (15, -54), (17.2, -36), (17.5, -10), (17.9, 4.2), (20, 4.4), (21.6, -1), (24.5, -20), (28, -45), (21, -71),
         (8, -85), (-8, -86), (-22, -74), (-29, -48), (-28, -22), (-24.2, -2), (-21.8, 8)]
# height of the rock at a few places (x, z, y)
TOPS = [(-23.4, -2, 19), (-20.5, 6, 21.5), (-17.2, 8, 20.5), (-16.6, -2, 24.5), (-17, -13, 28.5), (-16, -26, 28), (-17, -42, 29), (-23, -15, 23),
        (-28, -32, 18), (-17, -60, 27), (-8, -76, 20), (0, -78, 18), (9, -76, 24), (16, -60, 32), (18.5, -36, 30.5), (18.5, -14, 28),
        (18.8, 2, 23.6), (20.8, -2, 24.4), (24, -24, 21), (26, -48, 20)]
LEFT_ROCK = [(-15.0, 15.5), (-12.8, 18.6), (-10.6, 17.2), (-10.4, 12), (-12.4, 9), (-15.3, 10)]
SPIRE = [(28.6, -20), (32.2, -17), (35.2, -21.5), (34.8, -31), (31, -33), (28, -30)]
TERRACE_ROCK = [(9.0, 11), (10.6, 13.8), (14.2, 13.0), (18.0, 9.6), (18.6, 4), (17.4, -5), (11.8, -4), (9.6, 4)]
TERRACE_Y = 9.0

# ---- where you can walk ----------------------------------------------------------------
COURT_Y = 1.5
WALL_Z = -34.0
GATE_X = (-3.4, 1.3)
GATE_STEPS = dict(z0=-31.4, z1=-35.8)             # water up to the court
STAIR = dict(x0=13.6, x1=17.1, z0=-37.0, z1=-3.5, y0=COURT_Y, y1=TERRACE_Y, steps=34)
TERRACE = [(11.2, 10.6), (14.2, 11.2), (18.2, 8.6), (18.4, 5.2), (17.2, 4.6), (17.2, -3.6), (13.4, -3.6), (11.6, 0)]

# ---- doors. Each one opens on the same island in another year --------------------------
DOORS = [
    dict(name='grove',   x=-1.0,  y=COURT_Y,   z=-67.0, face=0.0,   w=2.2, h=4.2),   # end of the cypress walk
    dict(name='court',   x=-13.6, y=COURT_Y,   z=-46.0, face=90.0,  w=1.6, h=3.0),   # west wall of the court
    dict(name='terrace', x=13.2,  y=TERRACE_Y, z=6.6,   face=0.0,   w=1.5, h=2.8),   # stands free, up on the terrace
]

# ---- cypresses: x, z, height, radius ---------------------------------------------------
# tops read off the painting, then a second row behind so the grove stays dark
def _tree(px, py, d, r): x, y, z = from_painting(px, py, d); return (x, z, y - COURT_Y, r)
TREES = [_tree(690, 90, 110, 3.3), _tree(850, 45, 111, 3.5), _tree(565, 170, 110, 2.0), _tree(612, 190, 123, 2.1), _tree(970, 125, 112, 2.0),
         _tree(905, 158, 118, 1.7), _tree(790, 180, 121, 2.7), _tree(660, 235, 124, 2.4), _tree(880, 210, 126, 2.4), _tree(935, 235, 124, 1.8),
         (-7.4, -62.5, 25, 1.7), (-5.6, -56, 27, 2.0), (5.0, -59, 28, 2.2), (10.2, -56, 24, 1.9), (-8.2, -43, 21, 1.7), (6.4, -46.5, 23, 1.8)]
