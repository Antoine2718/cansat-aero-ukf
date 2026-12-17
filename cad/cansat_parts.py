"""CanSat structure (mm). Envelope: diameter 80 x 200. Run: python cad/cansat_parts.py"""
from pathlib import Path
from build123d import *

OD, WALL = 76.0, 2.0
ID = OD - 2 * WALL
LOWER_H, UPPER_H, SPIGOT = 112.0, 84.0, 8.0
M3_PILOT, M25_PILOT = 2.6, 2.1
UP = (Align.CENTER, Align.CENTER, Align.MIN)

def cyl(d, h, z=0):
    return Pos(0, 0, z) * Cylinder(d / 2, h, align=UP)

def radial_holes(part, z, d, n=3):
    for i in range(n):
        part -= Rot(0, 0, 60 + 360 * i / n) * Pos(OD/2, 0, z) * Cylinder(d/2, 12, rotation=(0, 90, 0))
    return part

def lower_tube():
    p = cyl(OD, LOWER_H) - cyl(ID, LOWER_H, 3)
    p -= cyl(14, 3)                                          # camera window
    p -= Pos(OD/2, 0, 60) * Box(10, 13, 9)                   # main power switch
    p -= Pos(-OD/2, 0, 60) * Box(10, 13, 9)                  # telemetry switch
    p -= Pos(0, OD/2, 25) * Box(8, 10, 6)                    # release microswitch
    return radial_holes(p, LOWER_H - SPIGOT/2, 3.4)     # screw clearance

def upper_tube():
    p = cyl(OD, UPPER_H) - cyl(ID, UPPER_H)
    spig = cyl(ID - 0.4, SPIGOT, -SPIGOT) - cyl(ID - 6, SPIGOT, -SPIGOT)
    p += spig + (cyl(ID, 3) - cyl(ID - 6, 3))
    p += cyl(ID, 3)                                          # astronaut bay floor
    p += cyl(ID, 4, 55)                                      # parachute bulkhead
    for x in (-10, 10):                                      # bridle holes
        p -= Pos(x, 0, 55) * cyl(5, 4)
    p -= Pos(0, -OD/2, 29) * Box(46, 30, 50)                 # astronaut exit
    return radial_holes(p, -SPIGOT/2, M3_PILOT)

def door():
    """Curved hatch; lower lip hinge, upper tab caught by the solenoid pin."""
    shell = (cyl(OD, 49.4) - cyl(ID, 49.4)) & (Pos(0, -OD/2, 24.7) * Box(45.2, 30, 49.4))
    tab = Pos(0, -ID/2 + 3, 46) * Box(8, 6.4, 4)
    tab -= Pos(0, -ID/2 + 4, 46) * Cylinder(1.6, 6)
    return shell + tab

def sled():
    """Carries Pi Zero 2 W (58 x 23 hole pattern), battery on the back, camera below."""
    d = ID - 0.6
    base = cyl(d, 3) - cyl(14, 3)
    for x in (-10.5, 10.5):                                  # camera module holes
        for y in (-6.25, 6.25):
            base -= Pos(x, y, 0) * cyl(2.1, 3)
    plate = Pos(0, 10, 3) * Box(42, 3, 92, align=UP)
    for x in (-11.5, 11.5):
        for z in (20, 78):
            plate += Pos(x, 6.5, z) * Cylinder(2.8, 4, rotation=(90, 0, 0))
            plate -= Pos(x, 8, z) * Cylinder(M25_PILOT/2, 10, rotation=(90, 0, 0))
    for z in (14, 80):                                       # battery strap slots
        for x in (-16, 16):
            plate -= Pos(x, 10, z) * Box(3, 6, 8)
    top = (cyl(d, 3, 95) - cyl(24, 3, 95))
    return base + plate + top

def astronaut():
    body = cyl(24, 26) + Pos(0, 0, 32) * Sphere(9)
    loop = Pos(0, 0, 42) * Box(10, 4, 8)
    loop -= Pos(0, 0, 43) * Cylinder(2, 8, rotation=(90, 0, 0))
    return body + loop

PARTS = dict(lower_tube=lower_tube, upper_tube=upper_tube, door=door,
             sled=sled, astronaut=astronaut)

if __name__ == "__main__":
    out = Path(__file__).parent / "stl"; out.mkdir(exist_ok=True)
    for name, make in PARTS.items():
        part = make()
        bb = part.bounding_box().size
        print(f"{name:11s} solids={len(part.solids())} valid={part.is_valid} "
              f"size={bb.X:.0f}x{bb.Y:.0f}x{bb.Z:.0f} volume={part.volume/1000:.0f}cm3")
        export_stl(part, str(out / f"{name}.stl"))
