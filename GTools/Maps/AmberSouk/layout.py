"""Amber Souk. Coordinates in metres, +Z north. Shared by Blender and Unity."""
from pathlib import Path
import json
from streets import verges

ROOT = Path(__file__).resolve().parents[3]
ART = ROOT / 'Assets/Art/Maps/AmberSouk'
SOURCE = ROOT / 'ArtSource/AmberSouk'
PREVIEW = ROOT / 'Assets/Resources/UI/MapPreviews/AmberSouk.png'
blocks = []
width, depth = 144, 128
sites = [(-52, 10), (52, 9)]
radius = 3.5


def block(kind, x, z, w, d, h):
    blocks.append(dict(name=f'{kind}_{len(blocks):03}', x=x, z=z, w=w, d=d, h=h))


def parcel(kind, x1, x2, z1, z2, h):
    block(kind, (x1+x2)/2, (z1+z2)/2, x2-x1, z2-z1, h)


# The perimeter is the only repeated grid. The port, spa and entry courts use
# separately authored footprints with no mirrored instances or shared lane widths.
for x in range(-64,65,16):
    block('Curtain',x,-65,16,2,4.1)
    block('Curtain',x,65,16,2,4.1)
for z in range(-56,57,16):
    block('Quay',-73,z,2,16,3.1)
    block('Curtain',73,z,2,16,4.1)

# Four sealed city blocks define all crossings. No street passes through a roof.
# West shortcut lies south of the well, east shortcut meets the dye gate farther north.
parcel('Wharf',-42,-10,-43,-6,3.8)
parcel('Fort',-41,-10,4,40,4.2)
parcel('Riad',10,42,-43,11,3.6)
parcel('Oasis',10,41,21,43,3.5)
parcel('Wall',-25,-13,-6,-3.3,2.9)
parcel('Hedge',-40,-31,1,4,2.45)
parcel('Garden',10,20,11,14.4,2.85)
parcel('Wall',28,37,17.7,21,3.1)
# Mid is a single bent boulevard with a well in a shallow recess. Interleaving
# buttresses mask spawn-to-spawn sight without making a second route down mid.
parcel('Wall',-10,-1,-37,-32,3.1)
parcel('Hedge',-1.5,10,-24,-19,2.45)
parcel('Well',4.6,10,-1.2,4.2,3.1)
parcel('Wall',-10,-4,9,16,3.2)
parcel('Garden',-1,10,27,32,2.95)
parcel('Wall',-10,-6,36,40,2.95)

# A long. Outer walls form the port frontage, with only one working crane.
parcel('Depot',-72,-53,-64,-46,4.35)
parcel('Depot',-53,-34,-64,-58,4.6)
parcel('Garden',-34,-14,-64,-59,2.95)
parcel('Wall',-72,-63,-46,-34,3.2)
parcel('Depot',-72,-61,-34,-21,4.5)
parcel('Wall',-72,-67,-21,-16,3.2)
parcel('Hedge',-72,-65,-16,-8,2.45)
parcel('House',-72,-62,-8,3,4.35)
parcel('Gantry',-70,-62,3,9,3.2)
parcel('Wall',-72,-70,3,9,3.3)
parcel('Depot',-72,-64,9,27,4.55)
parcel('Garden',-72,-59,27,36,3.15)
parcel('House',-72,-60,36,48,4.7)
parcel('Depot',-72,-52,48,64,4.4)
parcel('House',-52,-41,53,64,4.3)
parcel('Wall',-41,-24,56,64,3.25)
parcel('House',-24,-11,58,64,4.1)
parcel('Garden',-51,-42,-42,-33,2.95)
parcel('Wall',-47,-42,-24,-15,3.1)
parcel('Depot',-51,-42,-13,-6,3.9)
parcel('Freight',-51,-44.5,-6,-3.1,2.84)
parcel('Crate',-47.5,-44.5,-3.1,-.1,2.72)
parcel('Crate',-56,-53,15,18,2.72)
parcel('Hedge',-47,-41,11.5,14.5,2.45)
parcel('Wall',-47,-41,24,33,3.15)
parcel('Wall',-64,-57,19,23,3.1)
parcel('Wall',-34,-24,40,44,3.05)

# B opens into a close court. A weaving approach rounds the bazaar from
# the east. Its only other entrance meets the north side of the courtyard.
parcel('House',15,33,-64,-57,4.2)
parcel('Wall',33,52,-64,-58,3.2)
parcel('House',52,72,-64,-43,4.25)
parcel('Garden',61,72,-43,-31,2.8)
parcel('House',57,72,-31,-22,4.2)
parcel('House',64,72,-22,0,4.55)
parcel('Wall',55,64,-13,-9,3.15)
parcel('House',61,72,0,17.2,4.6)
parcel('Hedge',57.5,61,8,14.2,2.45)
parcel('Wall',49,61,14.2,17.2,3.15)
parcel('Garden',58,72,17.2,26,2.95)
parcel('Hammam',54,72,26,44,4.5)
parcel('House',58,72,44,64,4.3)
parcel('Garden',39,58,55,64,2.8)
parcel('House',19,39,59,64,4.7)
parcel('Hedge',42,48,-39,-32,2.45)
parcel('House',42,49,-22,-12,4.3)
parcel('Wall',42,48,-5,3.4,3.2)
parcel('Bazaar',48,57.5,-.9,4.4,3.1)
parcel('Wall',48,57.5,-5,-.9,3.2)
parcel('Wall',42,47,8.2,11,3.05)
parcel('House',41,46,26,37,4.2)
parcel('Hedge',51,54,32,40,2.45)
parcel('Wall',21,27,43,47,3.05)


def xyz(p):
    return dict(x=p[0], y=0, z=p[1])


def spawns(end):
    return [dict(position=xyz((x + (8 if end < 0 else 1.6), -47 if end < 0 else 62)), yaw=0 if end < 0 else 180)
            for x in (0, -2.2, 2.2, -4.4, 4.4)]


def tactics():
    lanes, holds = [], []

    def route(lane, site, name, path, aim):
        lanes.append(dict(lane=lane, name=name, site=site, waypoints=list(map(xyz, path)), lookAt=xyz(aim)))

    route(0, 0, 'A / 码头长街', [(-15,-53),(-33,-50),(-49,-47),(-56,-39),(-56,-24),(-56,-12),(-57,6)], (-57,-16))
    route(1, 0, 'A / 船厂短巷', [(3,-40),(3,-29),(-4,-26),(-4,-18),(-2,-3),(-14,-.6),(-28,-.5),(-42,-1.4),(-43,1.7),(-49,3)], (-52,8))
    route(2, 1, 'B / 布市折巷', [(13,-53),(34,-51),(48,-46),(52,-38),(52,-23),(52,-7),(59,-7),(59,6),(55,6)], (55,6))
    route(3, 1, 'B / 染坊侧门', [(3,-40),(3,-29),(-4,-26),(-4,-18),(-2,3),(2,12),(6,17),(23,16),(37,14),(46,13)], (48,12))
    route(4, 0, 'A / 长街守位', [(-17,52),(-35,49),(-49,44),(-52,31),(-51,22),(-51,13),(-57,9)], (-57,-15))
    route(5, 0, 'A / 内巷守位', [(-3,45),(-5,30),(-4,23),(1,14),(-1,1),(-15,-.6),(-27,-1),(-40,-1.4)],(-44,2))
    route(6, 1, 'B / 布市守位', [(13,53),(29,52),(42,49),(48,41),(48,29),(47,19),(47,12.5),(55,12)], (56,5))
    route(7, 1, 'B / 侧门守位', [(-3,45),(-5,30),(-4,23),(1,17),(19,17),(26,15),(39,14),(46,13)],(48,11))
    route(8, -1, '井庭 / 机动', [(-3,45),(-5,30),(-4,23),(1,14),(0,6)], (0,-8))
    for i, pairs in enumerate((
        [((-57,10),(-57,-16)), ((-55,3),(-56,-10)), ((-44,2),(-38,-1)),
         ((-48,14),(-49,4)), ((-51,11),(-50,21))],
        [((48,12),(47,20)), ((47,6),(43,6)), ((56,6),(59,5)),
         ((56,12),(56,5)), ((52,10),(47,6))])):
        holds.extend(dict(site=i, position=xyz(p), lookAt=xyz(aim)) for p,aim in pairs)
    return dict(attackSpawns=spawns(-1), defendSpawns=spawns(1),
                sites=list(map(xyz, sites)), routes=sorted(lanes, key=lambda l:l['lane']), holds=holds)


def write_layout():
    ART.mkdir(parents=True, exist_ok=True)
    data = dict(blocks=blocks, radius=radius, width=width, depth=depth,
                grass=[dict(x=x, z=z, w=w, d=d) for x,z,w,d in verges])
    for name, data in [('Blocks', data), ('DemolitionLayout', tactics())]:
        (ART / (name+'.json')).write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    write_layout()
