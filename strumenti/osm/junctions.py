#!/usr/bin/env python3
"""Uscite autostradali (highway=motorway_junction: nome e numero) e cartelli di direzione (destination=*)
sulle rampe e strade principali, per le istruzioni del navigatore."""
import osmium, json, sys
class H(osmium.SimpleHandler):
    def __init__(s):
        super().__init__(); s.J = []; s.D = []
    def node(s, n):
        if n.tags.get('highway') == 'motorway_junction':
            nm = n.tags.get('name') or ''; ref = n.tags.get('ref') or ''
            if nm or ref: s.J.append([round(n.location.lon, 5), round(n.location.lat, 5), nm, ref])
    def way(s, w):
        h = w.tags.get('highway') or ''
        if h not in ('motorway', 'motorway_link', 'trunk', 'trunk_link', 'primary', 'primary_link'): return
        d = w.tags.get('destination') or ''; dr = w.tags.get('destination:ref') or ''
        if not d and not dr: return
        try:
            nodes = [(n.location.lon, n.location.lat) for n in w.nodes if n.location.valid()]
        except Exception: return
        if len(nodes) < 2: return
        # un punto poco dopo l'inizio della strada (dove c'è il cartello)
        i = min(1, len(nodes) - 1); x, y = nodes[i]
        x0, y0 = nodes[0]
        s.D.append([round(x0, 5), round(y0, 5), round(x, 5), round(y, 5), d.replace(';', ', '), dr.replace(';', ', ')])
h = H()
h.apply_file(sys.argv[1], locations=True, idx='flex_mem')
json.dump({'j': h.J, 'd': h.D}, open(sys.argv[2], 'w'), ensure_ascii=False, separators=(',', ':'))
print('junctions', len(h.J), 'destinations', len(h.D))
