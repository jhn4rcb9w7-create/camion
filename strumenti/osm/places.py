#!/usr/bin/env python3
"""Comuni (admin_level 8), province (admin_level 6) e località (place=*) da OSM."""
import osmium, pickle, sys
from osmium.filter import TagFilter
PBF=sys.argv[1]
wkb=osmium.geom.WKBFactory()
areas=[];places=[]
PL={'city','town','village','hamlet','suburb','quarter','neighbourhood','isolated_dwelling','locality'}
fp=osmium.FileProcessor(PBF).with_locations(osmium.index.create_map('sparse_file_array,/home/user/osm/pl.nodes.idx')).with_areas(TagFilter(('boundary','administrative')))
n=0
for o in fp:
    n+=1
    if o.is_node():
        t=o.tags
        if t.get('place') in PL and t.get('name'):
            places.append((o.id,t.get('place'),t.get('name'),t.get('name:it'),o.location.lon,o.location.lat))
    elif o.is_area():
        t=o.tags
        if t.get('boundary')=='administrative' and t.get('admin_level') in ('4','6','8'):
            try: g=wkb.create_multipolygon(o)
            except Exception: continue
            areas.append((t.get('admin_level'),dict(t),g,o.orig_id(),o.from_way()))
pickle.dump({'areas':areas,'places':places},open('/home/user/osm/places.pkl','wb'))
print('areas',len(areas),'places',len(places),flush=True)
