# -*- coding: utf-8 -*-
"""世界地图生成器：用 Natural Earth 110m 真实海岸线栅格化成 111×62 六边形掩码，再叠生态带与山系。"""
import json, os, sys, io

COLS, ROWS = 111, 62
LAT_TOP, LAT_BOT = 84.0, -90.0
SRC = '/tmp/land110.geojson'

def row_lat(r): return LAT_TOP - (r + 0.5) * (LAT_TOP - LAT_BOT) / ROWS
def row_of(lat): return int((LAT_TOP - lat) * ROWS / (LAT_TOP - LAT_BOT))
def lon_col(lon): return int((lon + 180) / 360.0 * COLS)

d = json.load(open(SRC))
polys = []
for f in d['features']:
    g = f['geometry']
    if g['type'] == 'Polygon': polys.append(g['coordinates'])
    elif g['type'] == 'MultiPolygon': polys.extend(g['coordinates'])

def pip(lon, lat, ring):
    inside = False
    n = len(ring); j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside

def is_land(lon, lat):
    for poly in polys:
        if not pip(lon, lat, poly[0]): continue
        if any(pip(lon, lat, h) for h in poly[1:]): continue
        return True
    return False

g = []
for r in range(ROWS):
    lat = row_lat(r)
    line = []
    for c in range(COLS):
        lon = -180 + (c + 0.5) * 360.0 / COLS
        line.append('#' if is_land(lon, lat) else '.')
    g.append(line)

def put(lon, lat, ch, only='#^~'):
    r, c = row_of(lat), lon_col(lon)
    if 0 <= r < ROWS and 0 <= c < COLS and g[r][c] in only:
        g[r][c] = ch

def ridge(pts, ch='^', width=1):
    for i in range(len(pts) - 1):
        (lo1, la1), (lo2, la2) = pts[i], pts[i + 1]
        n = max(1, int(max(abs(lo2 - lo1), abs(la2 - la1)) / 0.4))
        for k in range(n + 1):
            lo = lo1 + (lo2 - lo1) * k / float(n)
            la = la1 + (la2 - la1) * k / float(n)
            r, c = row_of(la), lon_col(lo)
            for dc in range(width):
                if 0 <= r < ROWS and 0 <= c + dc < COLS and g[r][c + dc] in '#^~':
                    g[r][c + dc] = ch

def river(pts):
    for i in range(len(pts) - 1):
        (lo1, la1), (lo2, la2) = pts[i], pts[i + 1]
        n = max(1, int(max(abs(lo2 - lo1), abs(la2 - la1)) / 0.5))
        for k in range(n + 1):
            lo = lo1 + (lo2 - lo1) * k / float(n)
            la = la1 + (la2 - la1) * k / float(n)
            r, c = row_of(la), lon_col(lo)
            if 0 <= r < ROWS and 0 <= c < COLS and g[r][c] == '#':
                g[r][c] = '~'

# 生态带
DESERT = [(14, 33, -17, 40), (13, 32, 34, 60), (24, 35, 60, 74), (36, 48, 78, 115),
          (-33, -17, 12, 25), (-33, -19, 116, 145), (-28, -17, -73, -67),
          (-50, -37, -73, -63), (28, 38, -120, -104), (37, 44, -121, -109),
          (-27, -18, 44, 49)]
JUNGLE = [(-15, 6, -78, -45), (-7, 6, 8, 31), (-11, 21, 92, 143), (-9, 0, 130, 150)]
for r in range(ROWS):
    lat = row_lat(r)
    for c in range(COLS):
        if g[r][c] != '#': continue
        lon = -180 + (c + 0.5) * 360.0 / COLS
        if lat >= 66 or lat <= -60: g[r][c] = 'T'
        elif any(a <= lat <= b and lo <= lon <= hi for (a, b, lo, hi) in DESERT): g[r][c] = 'D'
        elif any(a <= lat <= b and lo <= lon <= hi for (a, b, lo, hi) in JUNGLE): g[r][c] = 'R'

# 山系
ridge([(-152,62),(-135,58),(-124,52),(-117,45),(-112,38),(-108,32),(-104,26),(-100,20)])
ridge([(-124,46),(-121,41),(-118,36)])
ridge([(-80,35),(-77,40),(-73,44),(-70,46)])
ridge([(-72,8),(-71,-4),(-70,-18),(-70,-32),(-71,-46)])
ridge([(6,45),(10,46),(14,47),(18,46)])
ridge([(-8,31),(0,33),(7,35),(11,36)])
ridge([(6,60),(11,63),(16,67),(20,70)])
ridge([(60,66),(59,58),(59,52),(60,48)])
ridge([(40,43),(45,42),(49,40)])
ridge([(45,36),(49,33),(53,30),(57,28)])
ridge([(68,36),(74,35),(80,33),(86,29),(92,28),(96,28)])
ridge([(72,42),(80,42),(86,43),(90,44)])
ridge([(88,49),(94,50),(98,51)])
ridge([(103,34),(108,33),(112,33),(116,34)])
ridge([(136,35),(139,38),(141,42),(143,44)])
ridge([(100,22),(103,19),(105,15)])
ridge([(38,9),(40,13),(38,16)])
ridge([(29,-30),(31,-26),(30,-23)])
ridge([(146,-17),(149,-24),(148,-31),(147,-37)])
ridge([(-46,-10),(-44,-18),(-43,-24)])
ridge([(168,-18),(172,-21)])
ridge([(-60,-78),(-40,-82),(-20,-80),(10,-72),(40,-70),(70,-70),(100,-74),(140,-75),(170,-84)])
ridge([(110,-66),(120,-68)])

# 雪山
for r in range(ROWS):
    if row_lat(r) >= 76:
        for c in range(COLS):
            if g[r][c] == '#': g[r][c] = '*'
for (lo, la) in [(86, 29), (90, 28), (82, 31), (95, 29), (76, 34), (74, 36)]:
    put(lo, la, '*')
for r in range(ROWS):
    if row_lat(r) <= -84:
        for c in range(COLS):
            if g[r][c] in '#T^': g[r][c] = '*'

# 河流
river([(31, 26), (32, 23), (31, 20), (30, 16)])
river([(31, 12), (30, 9)])
river([(-56, -3), (-60, -4), (-63, -6)])
river([(-90, 36), (-90, 33), (-91, 31)])
river([(112, 30), (116, 31), (120, 32)])
river([(104, 34), (108, 33)])
river([(45, 50), (47, 48), (48, 47)])
river([(78, 27), (82, 26), (86, 25)])
river([(-46, -6), (-50, -5), (-54, -5)])
river([(10, 48), (14, 48), (18, 47)])
river([(-120, 46), (-119, 44), (-120, 42)])
river([(52, 48), (48, 46), (45, 44)])

rows = [''.join(r) for r in g]
body = '\n'.join(rows)
io.open('/tmp/mask_final.txt', 'w').write(body)
land = sum(s.count(ch) for s in rows for ch in '#^~*TDR')
print('land', land, 'of', COLS * ROWS, 'snow', sum(s.count('*') for s in rows))
print('rows', len(rows), 'width', len(rows[0]))

cities = {'柏林': (13.4, 52.5), '伦敦': (-0.1, 51.5), '莫斯科': (37.6, 55.8), '北平': (116.4, 39.9),
          '南京': (118.8, 32.0), '东京': (139.7, 35.7), '华盛顿': (-77, 38.9), '新德里': (77.2, 28.6),
          '开罗': (31.2, 30.0), '悉尼': (151.2, -33.9), '圣保罗': (-46.6, -23.5), '洛杉矶': (-118.2, 34.1),
          '开普敦': (18.4, -33.9), '布宜诺斯艾利斯': (-58.4, -34.6), '渥太华': (-75.7, 45.4),
          '雅加达': (106.8, -6.2), '重庆': (106.5, 29.6), '首尔': (127.0, 37.5), '罗马': (12.5, 41.9),
          '马德里': (-3.7, 40.4)}
bad = 0
for n, (lo, la) in cities.items():
    r, c = row_of(la), lon_col(lo)
    ch = rows[r][c] if 0 <= r < ROWS and 0 <= c < COLS else '?'
    if ch == '.':
        bad += 1
        print('WATER', n, r, c)
print('city water count =', bad)
