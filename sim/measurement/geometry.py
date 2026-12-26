"""Copper of the board as JSON for strays.py (kipy): tracks, pads and filled zones by net and layer, IPC frame (mm).

  tools/p2k/bin/kipy sim/measurement/geometry.py OUT.json [BOARD.kicad_pcb]
"""
import json
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[2] if len(sys.argv) > 2 else 'kicad/ac_psu.kicad_pcb')
T = pcbnew.ToMM
n = b.GetCopperLayerCount()
L = ['F.Cu'] + [f'In{i}.Cu' for i in range(1, n - 1)] + ['B.Cu']
I = {b.GetLayerID(x): i for i, x in enumerate(L)}
o=dict(tracks=[],vias=[],pads=[],zones=[],parts={})
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA': p=t.GetPosition(); o['vias'].append([t.GetNetname(),T(p.x),-T(p.y),T(t.GetWidth(pcbnew.F_Cu))])
    else:
        a,c=t.GetStart(),t.GetEnd(); o['tracks'].append([t.GetNetname(),I[t.GetLayer()],T(a.x),-T(a.y),T(c.x),-T(c.y),T(t.GetWidth())])
for f in b.GetFootprints():
    q=f.GetPosition(); o['parts'][f.GetReference()]=[T(q.x),-T(q.y),f.IsFlipped()]
    for p in f.Pads():
        if not p.IsOnCopperLayer(): continue
        for lid,i in I.items():
            if p.IsOnLayer(lid):
                s=pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s,lid,0,10000,pcbnew.ERROR_INSIDE)
                if s.OutlineCount():
                    u=s.Outline(0); o['pads'].append([p.GetNetname(),i,f.GetReference(),p.GetNumber(),[[T(u.CPoint(k).x),-T(u.CPoint(k).y)] for k in range(u.PointCount())]])
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for lid,i in I.items():
        if z.IsOnLayer(lid):
            s=z.GetFilledPolysList(lid)
            for k in range(s.OutlineCount()):
                u=s.Outline(k); H=[]
                for h in range(s.HoleCount(k)):
                    v=s.Hole(k,h); H.append([[T(v.CPoint(m).x),-T(v.CPoint(m).y)] for m in range(v.PointCount())])
                o['zones'].append([z.GetNetname(),i,[[T(u.CPoint(m).x),-T(u.CPoint(m).y)] for m in range(u.PointCount())],H])
json.dump(o,open(sys.argv[1],'w')); print({k:len(v) for k,v in o.items()})
