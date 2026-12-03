import osmium
class H(osmium.SimpleHandler):
    def way(s,w):
        t=w.tags
        if t.get('bridge') and t.get('highway') in ('motorway','trunk','primary','secondary','tertiary','unclassified') :
            try: xs=[n.lon for n in w.nodes];ys=[n.lat for n in w.nodes]
            except osmium.InvalidLocationError: return
            L=0
            import math
            for i in range(1,len(xs)): L+=math.hypot((xs[i]-xs[i-1])*78000,(ys[i]-ys[i-1])*111000)
            if L>300 and 10.2<xs[0]<11.3 and 44.85<ys[0]<45.1:
                print(w.id,round(L),{k:v for k,v in t if k in('highway','name','ref','maxweight','maxweight:hgv','hgv','maxweight:conditional','hgv:conditional','access','maxaxleload','maxweightrating','maxheight','note','motor_vehicle','goods','maxweight:signed') or 'conditional' in k or 'weight' in k})
H().apply_file('italy.osm.pbf',locations=True,idx='sparse_file_array,/home/user/osm/it.nodes.idx')
