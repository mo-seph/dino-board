#!/usr/bin/env python3
"""What the printed case needs to know about the board: case/board.json, from dinolight.kicad_pcb.
Run with KiCad's Python, only when the board changes:

    $KPY tools/case_board.py

Board coordinates in mm as KiCad shows the parts side (head on the right, y down). For every footprint:
where it is, which way it is turned, and the box round its drawn body (fabrication layer, else courtyard,
else pads)."""
import json, os
import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mm = lambda v: round(pcbnew.ToMM(v), 4)
board = pcbnew.LoadBoard(os.path.join(ROOT, 'dinolight.kicad_pcb'))

outline = None
for d in board.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.ShowShape() == 'Polygon':
        ring = d.GetPolyShape().Outline(0)
        outline = [[mm(ring.CPoint(i).x), mm(ring.CPoint(i).y)] for i in range(ring.PointCount())]
assert outline, 'the board edge is expected to be one polygon on Edge.Cuts'


def box(f, layers):
    xs, ys = [], []
    for g in f.GraphicalItems():
        if g.GetLayer() in layers and g.GetClass() == 'PCB_SHAPE':
            r = g.GetBoundingBox()
            xs += [r.GetLeft(), r.GetRight()]
            ys += [r.GetTop(), r.GetBottom()]
    return [mm(min(xs)), mm(min(ys)), mm(max(xs)), mm(max(ys))] if xs else None


parts = []
for f in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
    xs, ys, drills = [], [], []
    for pad in f.Pads():
        r = pad.GetBoundingBox()
        xs += [r.GetLeft(), r.GetRight()]
        ys += [r.GetTop(), r.GetBottom()]
        if pad.GetDrillSize().x > 0:
            drills.append([mm(pad.GetPosition().x), mm(pad.GetPosition().y), mm(pad.GetDrillSize().x)])
    pads = [mm(min(xs)), mm(min(ys)), mm(max(xs)), mm(max(ys))] if xs else None
    p = f.GetPosition()
    parts.append({'ref': f.GetReference(), 'value': f.GetValue(), 'fp': str(f.GetFPID().GetLibItemName()),
                  'x': mm(p.x), 'y': mm(p.y), 'rot': f.GetOrientationDegrees(),
                  'side': 'F' if f.GetLayer() == pcbnew.F_Cu else 'B',
                  'box': box(f, [pcbnew.F_Fab]) or box(f, [pcbnew.F_CrtYd]) or pads, 'drills': drills})
path = os.path.join(ROOT, 'case', 'board.json')
with open(path, 'w') as out:
    out.write('{"outline": %s,\n"parts": [\n%s\n]}\n' % (json.dumps(outline), ',\n'.join(json.dumps(p) for p in parts)))
print('%d outline points, %d parts -> %s' % (len(outline), len(parts), path))
