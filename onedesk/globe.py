"""Lightweight decorative globe illustration for the home page."""
import math
import random
from functools import lru_cache

# Simplified coastline shapes for the illustration, in longitude/latitude.
LAND = [
    [(-168,72),(-145,70),(-130,60),(-123,49),(-124,41),(-117,32),(-110,29),(-106,23),(-98,17),(-91,18),(-86,21),(-82,25),(-81,31),(-75,36),(-67,45),(-60,48),(-56,55),(-65,60),(-78,63),(-82,70),(-100,74),(-125,72),(-145,74)],
    [(-81,12),(-73,11),(-66,10),(-60,7),(-51,4),(-48,-1),(-35,-6),(-39,-15),(-46,-23),(-52,-31),(-58,-38),(-65,-46),(-70,-55),(-75,-48),(-73,-36),(-71,-24),(-77,-12),(-81,-5),(-78,2)],
    [(-54,60),(-43,60),(-28,68),(-20,77),(-31,83),(-47,84),(-61,80),(-68,74),(-58,67)],
    [(-10,36),(-9,43),(-2,48),(-5,53),(2,58),(9,55),(17,59),(23,65),(30,70),(42,68),(48,62),(58,58),(69,60),(80,68),(105,74),(135,70),(160,65),(177,62),(160,54),(143,48),(140,39),(130,35),(121,29),(120,22),(109,18),(106,10),(102,2),(96,6),(98,17),(90,22),(83,18),(78,8),(72,20),(65,25),(57,26),(53,31),(48,30),(42,37),(36,42),(29,41),(26,36),(20,39),(16,45),(12,44),(15,40),(12,37),(7,43),(3,42),(-2,36)],
    [(-17,35),(-6,36),(10,37),(23,32),(32,31),(35,23),(43,12),(51,11),(46,2),(42,-1),(40,-12),(35,-21),(32,-28),(20,-35),(15,-31),(12,-19),(8,-5),(1,5),(-8,5),(-16,13),(-17,22)],
    [(-8,50),(-6,58),(0,59),(2,52),(-3,50)],
    [(-24,63),(-14,64),(-13,67),(-22,67)],
    [(47,-13),(50,-16),(48,-25),(44,-25),(43,-19)],
    [(112,-11),(123,-14),(132,-12),(141,-16),(153,-27),(146,-39),(133,-35),(121,-35),(113,-28)],
    [(95,5),(104,-2),(106,-6),(100,-5)],[(108,7),(119,7),(117,-4),(110,-3)],
    [(130,32),(141,42),(145,44),(142,35),(136,33)],
]

def inside(lon, lat, polygon):
    hit = False
    for (x1,y1),(x2,y2) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y1 > lat) != (y2 > lat) and lon < (x2-x1)*(lat-y1)/(y2-y1)+x1:
            hit = not hit
    return hit

def project(lon, lat):
    lam, phi, tilt = map(math.radians, (lon + 28, lat, 13))
    return (math.cos(phi)*math.sin(lam),
            math.cos(tilt)*math.sin(phi)-math.sin(tilt)*math.cos(phi)*math.cos(lam),
            math.sin(tilt)*math.sin(phi)+math.cos(tilt)*math.cos(phi)*math.cos(lam))

def point(p):
    return f"{294 + 137*p[0]:.1f},{200 - 137*p[1]:.1f}"

def dense(poly):
    out = []
    for (a,b),(c,d) in zip(poly, poly[1:] + poly[:1]):
        n = max(1, int(max(abs(c-a),abs(d-b))/2))
        out.extend(project(a+(c-a)*i/n, b+(d-b)*i/n) for i in range(n))
    return out

def clipped(poly):
    out = []
    for a,b in zip(poly[-1:]+poly[:-1], poly):
        if (a[2] >= 0) != (b[2] >= 0):
            t = a[2]/(a[2]-b[2])
            out.append(tuple(a[i]+t*(b[i]-a[i]) for i in range(3)))
        if b[2] >= 0:
            out.append(b)
    return out

def grid_path(points):
    path, drawing = [], False
    for p in points:
        if p[2] >= 0:
            path.append(("L" if drawing else "M") + point(p))
            drawing = True
        else:
            drawing = False
    return "".join(path)

@lru_cache(maxsize=1)
def globe_svg():
    rng = random.Random(17)
    land = []
    for poly in LAND:
        visible = clipped(dense(poly))
        if len(visible) > 2:
            land.append('<path d="M' + "L".join(map(point, visible)) + 'Z"/>')
    grid = []
    for lat in range(-75, 76, 15):
        grid.append(grid_path(project(lon,lat) for lon in range(-180,181,2)))
    for lon in range(-180,180,15):
        grid.append(grid_path(project(lon,lat) for lat in range(-90,91,2)))
    dots = []
    for _ in range(11000):
        lon, lat = rng.uniform(-180,180), rng.uniform(-65,82)
        p = project(lon,lat)
        if p[2] > 0 and any(inside(lon,lat,poly) for poly in LAND):
            x, y = 294+137*p[0], 200-137*p[1]
            dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(.45,1.05):.2f}" opacity="{rng.uniform(.4,.95):.2f}"/>')
    stars = []
    for _ in range(100):
        x,y = rng.uniform(20,580),rng.uniform(15,400)
        stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rng.uniform(.4,1.35):.1f}" opacity="{rng.uniform(.15,.65):.2f}"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="420" viewBox="0 0 600 420">
    <defs>
      <radialGradient id="halo"><stop stop-color="#ffb63e" stop-opacity=".32"/><stop offset=".55" stop-color="#e77b19" stop-opacity=".12"/><stop offset="1" stop-color="#e77b19" stop-opacity="0"/></radialGradient>
      <radialGradient id="sea" cx=".32" cy=".28" r=".8"><stop stop-color="#80501e"/><stop offset=".38" stop-color="#3d271c"/><stop offset=".8" stop-color="#17121c"/><stop offset="1" stop-color="#9a5724"/></radialGradient>
      <linearGradient id="rim" x2="1" y2="1"><stop stop-color="#fff0b3"/><stop offset=".38" stop-color="#ffb33c"/><stop offset=".7" stop-color="#f78b25"/><stop offset="1" stop-color="#efc578"/></linearGradient>
      <filter id="glow" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="5"/></filter>
      <clipPath id="sphere"><circle cx="294" cy="200" r="137"/></clipPath>
    </defs>
    <ellipse cx="294" cy="200" rx="285" ry="210" fill="url(#halo)"/>
    <g fill="#ffd184">{''.join(stars)}</g>
    <g fill="none" stroke="#eaa84c" transform="rotate(-17 294 200)">
      <ellipse cx="294" cy="200" rx="245" ry="67" opacity=".55" stroke-width="1.5"/>
      <ellipse cx="294" cy="200" rx="258" ry="76" opacity=".34" stroke-dasharray="3 5"/>
      <ellipse cx="294" cy="200" rx="224" ry="57" opacity=".3"/>
    </g>
    <circle cx="294" cy="200" r="139" fill="none" stroke="#ffae41" stroke-width="8" filter="url(#glow)" opacity=".8"/>
    <circle cx="294" cy="200" r="137" fill="url(#sea)"/>
    <g clip-path="url(#sphere)">
      <g fill="#d28b39" fill-opacity=".22" stroke="#ffc66d" stroke-width=".9" stroke-opacity=".8">{''.join(land)}</g>
      <g fill="none" stroke="#e7ac64" stroke-width=".65" opacity=".32">{''.join(f'<path d="{g}"/>' for g in grid)}</g>
      <g fill="#ffd186">{''.join(dots)}</g>
    </g>
    <circle cx="294" cy="200" r="137" fill="none" stroke="url(#rim)" stroke-width="2.4"/>
    <g fill="none" stroke="#ffbf5b" transform="rotate(-17 294 200)">
      <path d="M49 200 A245 67 0 0 0 539 200" opacity=".75" stroke-width="1.7"/>
      <path d="M70 200 A224 57 0 0 0 518 200" opacity=".45"/>
    </g>
    <g stroke="#ffd38a" fill="#ffe1a3">
      <circle cx="74" cy="260" r="3"/><circle cx="503" cy="132" r="3"/>
      <path d="M294 45v25M282 62h24M431 200h23M137 200h20" opacity=".7"/>
    </g>
    <g fill="none" stroke="#eeb45f" stroke-width="1.4" opacity=".85" stroke-linejoin="round">
      <path d="M28 291h42M32 287h34M37 286l12-57 12 57M42 265h15M45 250h9M46 240h7M49 229v-8M38 280l21-13M42 268l15 12"/>
      <path d="M530 267h43M534 264h35M541 263v-34l8-13 8 13v34M545 231h8M549 216v-12M538 253h22M546 237h6v11h-6z"/>
      <path d="M501 75v-28l7-12 7 12v28M498 75h20M505 48h6v13h-6zM508 35v-8"/>
      <path d="M480 331h66M485 327v-17h56v17M493 309q2-15 20-22q18 7 20 22M513 287v-8M490 326v-10h8v10M527 326v-10h8v10M506 326v-10q7-8 14 0v10"/>
    </g>
    <g font-family="Arial,sans-serif" font-size="10" fill="#ffdb99">
      <g><rect x="35" y="103" width="112" height="31" rx="8" fill="#2c211c" stroke="#ad7435"/><text x="45" y="122">✦  Global guides</text></g>
      <g><rect x="435" y="283" width="126" height="31" rx="8" fill="#2c211c" stroke="#ad7435"/><text x="445" y="302">✦  Service workspace</text></g>
      <g><rect x="84" y="316" width="118" height="31" rx="8" fill="#2c211c" stroke="#ad7435"/><text x="95" y="335">✦  Document tools</text></g>
    </g>
    </svg>'''
