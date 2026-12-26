#!/usr/bin/env python3
"""Check the saved board kicad/ac_psu.kicad_pcb against the IPC-D-356A file (run under kipy).

Pads:  every IPC component pad has a footprint pad with that refdes and pin id within
       0.05 mm, and every footprint pad has an IPC pad (same check in reverse);
       nets: IPC nets and KiCad nets map one-to-one through the pads; N/C pins (and R87-4/5,
       which have no IPC net) sit on no net or KiCad's "unconnected-(...)" net.
Holes: the 4 IPC 'hole' records are plated mounting holes (3.0 mm drill, 3.2 mm since v6 step 24, 4.0 mm pad, no net).
Vias:  every IPC via has a board via at its position (0.01 mm) on the IPC net, and every board
       via is an IPC via.
Copper: every track and via has a net, every zone has a net (after tools/make_pcb.sh).

Usage: tools/p2k/bin/kipy tools/check_board.py [--pads-only]
"""
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import board_common as bc  # noqa: E402
import deviations  # noqa: E402


def mm(v):
    return pcbnew.ToMM(v)


def check_pads(board, recs, errors):
    ipc = {}
    for p in recs:
        if p["kind"] == "pad":
            ipc.setdefault((p["refdes"], p["pin"]), []).append(p)
    mapping, problems = bc.ipc_to_kicad_nets(board)
    errors.extend(problems)
    worst, npads, used = 0.0, 0, set()
    v4pads, pending = [], []
    swapped = deviations.footprint_changes()
    movedset = deviations.moved_parts()
    nswap = nmoved = 0
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if fp.IsBoardOnly():
            continue
        for pad in fp.Pads():
            if ref in swapped and not pad.GetNumber():
                continue   # paste-only pads of the swapped footprint
            npads += 1
            key = (ref, pad.GetNumber())
            c = pad.GetPosition()
            x, y = mm(c.x), -mm(c.y)
            cands = ipc.get(key, [])
            if ref in swapped:
                # v4 footprint swap: the pad lies in the ref's terminal area, on the IPC pin's net
                if deviations.in_terminal_area(x, y) != ref:
                    errors.append(f"{ref}-{pad.GetNumber()} at ({x:.3f},{y:.3f}): outside its terminal area (lib/v4_copper.csv)")
                if not cands:
                    errors.append(f"{ref}-{pad.GetNumber()}: no IPC pin {pad.GetNumber()}")
                else:
                    for q in cands:
                        used.add(id(q))
                    pending.append((ref, pad.GetNumber(), cands[0]["net"], pad.GetNetname()))
                nswap += 1
                continue
            if ref in movedset:
                # v5 moved part: no Proteus position to compare; the pad number is an IPC pin, on its net
                if not cands:
                    errors.append(f"{ref}-{pad.GetNumber()}: moved part pad without IPC pin")
                else:
                    for q in cands:
                        used.add(id(q))
                    q = cands[0]
                    pending.append((ref, pad.GetNumber(), "N/C" if q["net_raw"] == "N/C" or not q["net"] else q["net"],
                                    pad.GetNetname()))
                nmoved += 1
                continue
            added = deviations.added_parts().get(ref)
            if added and not cands and not pad.GetNumber():
                npads -= 1
                continue   # paste-only pads (TO-252 tab segments)
            if added and not cands:
                # v4 part: no Proteus position; its pads must be on the listed nets
                want = added["pins"].get(pad.GetNumber())
                if want is None:
                    errors.append(f"{ref}-{pad.GetNumber()}: v4 part pad not in lib/v4_deviations.csv")
                else:
                    v4pads.append(f"{ref}-{pad.GetNumber()}@({x:.3f},{y:.3f})")
                    pending.append((ref, pad.GetNumber(), want, pad.GetNetname()))
                continue
            if not cands:
                errors.append(f"{ref}-{pad.GetNumber()}: footprint pad without IPC pad")
                continue
            q = min(cands, key=lambda q: math.hypot(x - q["x_mm"], y - q["y_mm"]))
            d = math.hypot(x - q["x_mm"], y - q["y_mm"])
            used.add(id(q))
            worst = max(worst, d)
            if d > bc.TOL:
                errors.append(f"{ref}-{pad.GetNumber()}: {d:.3f} mm from the IPC pad")
            kn = pad.GetNetname()
            if q["net_raw"] == "N/C" or not q["net"]:
                if not bc.is_unconnected_net(kn):
                    errors.append(f"{ref}-{pad.GetNumber()}: N/C in IPC but on net {kn}")
            elif mapping.get(q["net"]) != kn:
                errors.append(f"{ref}-{pad.GetNumber()}: net {kn}, IPC net {q['net']} -> {mapping.get(q['net'])}")
    for ref, pin, want, kn in pending:
        want = deviations.new_net(want)   # v5 renames apply to the v4 rows
        if want == "N/C":
            if kn and not bc.is_unconnected_net(kn):
                errors.append(f"{ref}-{pin}: N/C in the deviation list but on net {kn}")
            continue
        if mapping.get(want, want) != kn:
            errors.append(f"{ref}-{pin}: net {kn}, v4 list {want} -> {mapping.get(want)}")
    if v4pads:
        print(f"check_board: v4 pads without Proteus pad (nets checked): {' '.join(v4pads)}")
    if swapped:
        if nmoved:
            print(f"check_board: {nmoved} pads of {len(movedset)} v5 moved parts (pad numbers and nets checked, not positions)")
        print(f"check_board: {nswap} pads of {len(swapped)} v4 footprint swaps in their terminal areas (nets checked): "
              f"{' '.join(sorted(swapped))}")
    for key, qs in ipc.items():
        for q in qs:
            if id(q) not in used:
                errors.append(f"{key[0]}-{key[1]}: IPC pad without footprint pad")
    return worst, npads, mapping


def check_ties(board, errors):
    """v4 fix 15: board-only cable-tie anchors TIE_<lead ref>, every hole inside its listed area."""
    ties = deviations.tie_anchors()
    fps = [fp for fp in board.GetFootprints() if fp.IsBoardOnly() and fp.GetReference().startswith("TIE_")]
    for fp in fps:
        lead = fp.GetReference()[4:]
        a = ties.get(lead)
        for pad in fp.Pads():
            c = pad.GetPosition()
            x, y = mm(c.x), -mm(c.y)
            if a is None or not (a[0] <= x <= a[2] and a[1] <= y <= a[3]):
                errors.append(f"{fp.GetReference()}: hole at ({x:.3f},{y:.3f}) outside its area (lib/v4_copper.csv 'TIE {lead}')")
            if pad.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH or pad.GetNetname():
                errors.append(f"{fp.GetReference()}: hole must be NPTH without net")
    if len(fps) != len(ties):
        errors.append(f"{len(fps)} cable-tie anchors on the board, {len(ties)} listed")
    return len(fps)


HOLE_DRILL = 3.2     # v6 step 24: M3 mounting holes H1-H4 (Proteus 3.0 mm)


def check_holes(board, recs, errors):
    holes = [p for p in recs if p["kind"] == "hole"]
    fps = [fp for fp in board.GetFootprints() if fp.IsBoardOnly() and not fp.GetReference().startswith(("TIE_", "FID"))]
    for fp in board.GetFootprints():   # v6 step 15: fiducials, board-only, one SMD pad without net
        if fp.GetReference().startswith("FID") and (not fp.IsBoardOnly() or len(fp.Pads()) != 1 or any(
                p.GetNetname() or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD for p in fp.Pads())):
            errors.append(f"{fp.GetReference()}: a fiducial must be board-only with one SMD pad without net")
    for h in holes:
        hit = []
        for fp in fps:
            for pad in fp.Pads():
                c = pad.GetPosition()
                if math.hypot(mm(c.x) - h["x_mm"], -mm(c.y) - h["y_mm"]) < 0.01:
                    hit.append((fp, pad))
        if len(hit) != 1:
            errors.append(f"mounting hole at ({h['x_mm']}, {h['y_mm']}): {len(hit)} board pads")
            continue
        fp, pad = hit[0]
        if abs(mm(pad.GetDrillSizeX()) - HOLE_DRILL) > 1e-3 or abs(mm(pad.GetSizeX()) - h["pad_w"]) > 1e-3 \
                or pad.GetAttribute() != pcbnew.PAD_ATTRIB_PTH or pad.GetNetname():
            errors.append(f"{fp.GetReference()}: hole {mm(pad.GetDrillSizeX())}/{mm(pad.GetSizeX())} mm, "
                          f"net {pad.GetNetname()!r} (want plated {HOLE_DRILL}/{h['pad_w']} mm, no net)")
    if len(fps) != len(holes):
        errors.append(f"{len(fps)} board-only footprints, {len(holes)} IPC holes")
    return len(holes)


def check_copper(board, recs, mapping, errors):
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    tracks = [t for t in board.GetTracks() if t.GetClass() != "PCB_VIA"]
    ipc_vias = [p for p in recs if p["kind"] == "via"]
    cut_nets = deviations.v5_cut_nets()
    pend_vias = []
    grid = {}
    for v in vias:
        c = v.GetPosition()
        grid.setdefault((round(mm(c.x), 1), round(-mm(c.y), 1)), []).append(v)
    matched = set()
    for q in ipc_vias:
        hit = None
        for dx in (-0.1, 0, 0.1):
            for dy in (-0.1, 0, 0.1):
                for v in grid.get((round(q["x_mm"] + dx, 1), round(q["y_mm"] + dy, 1)), []):
                    c = v.GetPosition()
                    if math.hypot(mm(c.x) - q["x_mm"], -mm(c.y) - q["y_mm"]) < 0.01:
                        hit = v
        if hit is None:
            if (deviations.in_pending(q["x_mm"], q["y_mm"]) or deviations.in_unrouted(q["x_mm"], q["y_mm"])
                    or q["net"] in cut_nets):
                pend_vias.append(q)   # v5: deleted with the old copper; the area is laid out in the GUI
            else:
                errors.append(f"IPC via ({q['x_mm']}, {q['y_mm']}) {q['net']}: no board via")
            continue
        matched.add(hit.m_Uuid.AsString())
        want = mapping.get(q["net"])
        if want is None:
            errors.append(f"IPC via ({q['x_mm']}, {q['y_mm']}): IPC net {q['net']} has no KiCad net")
        elif hit.GetNetname() != want:
            errors.append(f"via ({q['x_mm']}, {q['y_mm']}): net {hit.GetNetname()!r}, IPC {q['net']} -> {want}")
    v4vias = deviations.vias()
    nv4 = nnew = 0
    gone = deviations.gone_vias()      # v6: v4 vias deleted with their circuit (lib/v6_copper.csv kind gone)
    v4gone = [d for d in v4vias if (deviations.in_unrouted(d[0], d[1]) or any(math.hypot(d[0] - x, d[1] - y) < 0.01 for x, y in gone))
              and not any(math.hypot(d[0] - mm(v.GetPosition().x), d[1] + mm(v.GetPosition().y)) < 0.01 for v in vias)]
    v4vias = [d for d in v4vias if d not in v4gone]   # v4 vias deleted with the card-area re-layout
    for v in vias:
        if v.m_Uuid.AsString() not in matched:
            c = v.GetPosition()
            x, y = mm(c.x), -mm(c.y)
            hit = [d for d in v4vias if math.hypot(d[0] - x, d[1] - y) < 0.01]
            if not hit and deviations.in_unrouted(x, y):
                nnew += 1     # v5: a via of the new card-area layout
            elif not hit:
                errors.append(f"board via ({x:.3f}, {y:.3f}) is neither an IPC via nor a v4 via (lib/v4_copper.csv)")
            elif mapping.get(hit[0][2], hit[0][2]) != v.GetNetname():
                errors.append(f"v4 via ({x:.3f}, {y:.3f}): net {v.GetNetname()}, list {hit[0][2]}")
            else:
                nv4 += 1
    if nv4 != len(v4vias):
        errors.append(f"{len(v4vias)} v4 vias listed, {nv4} found on the board")
    if v4vias:
        print(f"check_board: {nv4} v4 vias (lib/v4_copper.csv) at their positions and nets")
    if nnew or v4gone:
        print(f"check_board: {nnew} new vias and {len(v4gone)} deleted v4 vias in the unrouted areas (lib/v5_copper.csv)")
    if pend_vias:
        print(f"check_board: {len(pend_vias)} Proteus vias deleted by v5 (pending-layout areas or cut v5 chains: "
              f"{', '.join(sorted({q['net'] for q in pend_vias}))})")
    nonet = [t for t in tracks if t.GetNetCode() <= 0]
    if nonet:
        errors.append(f"{len(nonet)} tracks without net")
    zones = list(board.Zones())
    zn = [z for z in zones if z.GetNetCode() <= 0 and not z.GetIsRuleArea()]
    if zn:
        errors.append(f"{len(zn)} zones without net")
    return len(tracks), len(vias), len(zones)


def main():
    board = pcbnew.LoadBoard(bc.BOARD)
    recs = bc.ipc_records()
    errors = []
    worst, npads, mapping = check_pads(board, recs, errors)
    nholes = check_holes(board, recs, errors)
    nties = check_ties(board, errors)
    print(f"check_board: {len(board.GetFootprints())} footprints, {npads} pads, worst pad offset {worst:.3f} mm "
          f"(limit {bc.TOL}), {len(mapping)} IPC nets mapped 1:1, {nholes} mounting holes, {nties} cable-tie anchors")
    if "--pads-only" not in sys.argv:
        nt, nv, nz = check_copper(board, recs, mapping, errors)
        print(f"check_board: {nt} tracks, {nv} vias, {nz} zones")
    for e in errors[:60]:
        print("check_board: ERROR " + e)
    if len(errors) > 60:
        print(f"check_board: ... {len(errors) - 60} more errors")
    print("check_board: " + ("FAILED" if errors else "OK"))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
