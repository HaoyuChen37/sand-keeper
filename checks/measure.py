"""Executed by Blender only. Read the evaluated surfaces in world space at frame 1."""
import bpy
import json
import math
from math import atan2, degrees, fsum, isfinite, radians
from mathutils import Vector as V, Matrix
from pathlib import Path
import sys
from collections import Counter

ARGS = sys.argv[sys.argv.index("--")+1:]
MODE = ARGS[0]
SC = bpy.context.scene
D = bpy.data
ORIGINAL = V((.594534278, -.352639884, 1.837990880))
LIFTED = ORIGINAL + V((0, 0, .12))
START_GRIP = V((.479, -.346, 1.174))
SAMPLES = {
    "L": [(47, (.200099364, -.064113326, 0.0)),
          (119, (.143483073, .136215627, 0.0)),
          (502, (.243802458, -.008464755, .000000451))],
    "R": [(2, (-.220448837, -.179494441, 0.0)),
          (532, (-.156757742, .015369661, 0.0)),
          (556, (-.265880048, -.119351208, .000000454))],
}
DIGITS = ("Index", "Middle", "Ring", "Little", "Thumb")
DG = None


def need(value, message):
    if not value:
        raise ValueError(message)


def refresh():
    global DG
    bpy.context.view_layer.update()
    DG = bpy.context.evaluated_depsgraph_get()


def obj(name):
    need(name in SC.objects, "Missing object " + name)
    return SC.objects[name].evaluated_get(DG)


def point(name):
    return obj(name).matrix_world.translation.copy()


def surface(name):
    ob = obj(name)
    need(ob.type in {"MESH", "CURVE"} and not ob.hide_render, "Missing surface " + name)
    tmp = ob.type == "CURVE"
    me = ob.to_mesh() if tmp else ob.data
    mat = ob.matrix_world.copy()
    try:
        need(len(me.polygons) > 0, "Empty surface " + name)
        return [mat @ v.co for v in me.vertices]
    finally:
        if tmp:
            ob.to_mesh_clear()


def mean(seq):
    return V([fsum(p[k] for p in seq)/len(seq) for k in range(3)])


def centre(name):
    return mean(surface(name))


def angle(a, b):
    need(min(a.length, b.length) > 1e-7, "Undefined direction")
    return degrees(atan2(a.cross(b).length, a.dot(b)))


def bone(name):
    arm = obj("Rig.SandKeeper")
    return arm.matrix_world @ arm.pose.bones[name].matrix


def xyz(q):
    return " ".join(f"{x:.7f}" for x in q)


def hand_centre():
    arm = obj("Rig.SandKeeper")
    return bone("Hand.L") @ arm.data.bones["Hand.L"].matrix_local.inverted() @ START_GRIP


def audit_source(report):
    info = report["notes"]
    modifiers = Counter(m.type for ob in SC.objects for m in ob.modifiers)
    rig = obj("Rig.SandKeeper")
    poses = len(rig.pose.bones)
    mats = len(D.materials)
    refs = list(bpy.utils.blend_paths(absolute=True))
    need(not refs and not D.libraries and not D.images and not D.texts and not D.actions
         and not D.sounds and not D.movieclips and not D.fonts and not D.cache_files,
         "Unexpected external resource or timeline data.")
    need(not SC.rigidbody_world and not any(ob.animation_data for ob in SC.objects),
         "Unexpected animation or simulation.")
    need(len(D.cameras) == 5 and all(cam.type == "ORTHO" for cam in D.cameras),
         "Missing view.")
    need(all(m.use_nodes and m.node_tree for m in D.materials), "Missing node materials.")
    need(all(not m.validate(verbose=False) for m in D.meshes), "Mesh validation changed data.")
    need(all(o.data.materials and all(o.data.materials) for o in SC.objects
             if o.type in {"MESH", "CURVE"}), "Missing material assignment.")
    need(poses == 66 and not modifiers["NODES"] and modifiers["MIRROR"] >= 1,
         "Unexpected source structure.")
    need(all(any(m.type == "ARMATURE" and m.object.name == "Rig.SandKeeper"
                     and m.show_render and m.show_viewport for m in SC.objects[key].modifiers)
             for key in ("Palm.L", "Arm.Skin.L", "Digit.Index.L", "Tunic.Inner", "Cape.Deep sky")),
         "Missing native armature binding.")
    for side in ("L", "R"):
        for digit in DIGITS:
            o = SC.objects["Digit." + digit + "." + side]
            groups = {g.name for g in o.vertex_groups}
            need(all(f"{digit}.{k:02}.{side}" in groups for k in range(1, 4)),
                 "Missing phalanx weights.")
            need(all(abs(sum(g.weight for g in v.groups)-1) < 1e-5 for v in o.data.vertices),
                 "Unnormalised finger weights.")
    info.append(f"SOURCE meshes={len(D.meshes)} curves={len(D.curves)} materials={mats} "
                f"cameras={len(D.cameras)} external={len(refs)} actions={len(D.actions)}")
    info.append(f"RIG bones={poses} weighted={modifiers['ARMATURE']} "
                f"subdivision={modifiers['SUBSURF']} solidify={modifiers['SOLIDIFY']} "
                f"mirror={modifiers['MIRROR']} geometry_nodes={modifiers['NODES']}")


def measure(report, target):
    failures = report["failed"]
    lines = report["lines"]

    def check(key, value, limit, unit="mm", strict=False):
        need(isfinite(value), "Non-finite value for " + key)
        passed = value < limit if strict else value <= limit
        lines.append(f"{key} {value:.6f} {unit} {'<' if strict else '<='} {limit:g} "
                     + ("OK" if passed else "FAIL"))
        if not passed:
            failures.append(key)

    orb = centre("SunPearl")
    grip = centre("Staff.Handle")
    pin = centre("Bracket.Pin")
    eyelet = centre("Pendulum.Eyelet")
    top, bottom = centre("Glass.Top"), centre("Glass.Bottom")
    stem = top - bottom
    lines.append("ORB_WORLD " + xyz(orb))
    lines.append("TARGET_WORLD " + xyz(target))
    check("orb", (orb-target).length*1000, 5)
    for side in ("L", "R"):
        eye = centre("Sclera." + side)
        axis = centre("Pupil." + side) - eye
        need(.028 < axis.length < .032, "Invalid eye surface separation.")
        check("gaze." + side, angle(axis, orb-eye), 3, "deg")
    # Match both the visible geometry and the native attachment witnesses.
    check("grip", 1000*max((grip-hand_centre()).length,
                          (grip-point("Anchor.Palm")).length,
                          (grip-point("Anchor.Handle")).length,
                          (point("Anchor.Palm")-point("Anchor.Handle")).length), 3)
    check("hinge", 1000*max((pin-eyelet).length, (pin-point("Anchor.Hinge")).length,
                           (point("Anchor.Eyelet")-eyelet).length,
                           (point("Anchor.Hinge")-point("Anchor.Eyelet")).length), 3)
    check("glass_up", angle(stem, V((0, 0, 1))), 2, "deg")
    # The full implement has to move. An isolated orb or a detached vial cannot stand in for it.
    spoke = (orb-grip).normalized()
    shaft = centre("Staff.Rosewood")
    rigid = max(abs((orb-grip).length-.674),
                (shaft-(grip-spoke*.286)).length,
                abs((pin-grip).length-.559800876),
                abs((pin-orb).length-.215575977),
                abs(stem.length-.152),
                (eyelet-(top+stem.normalized()*.036)).length)
    check("assembly", 1000*rigid, 3)
    for side, values in SAMPLES.items():
        sole = surface("Boot.Outsole." + side)
        need(len(sole) == 1250, "Keep the outsole cage and subdivision settings.")
        error = max((sole[k]-V(p)).length for k, p in values)
        check("sole." + side, 1000*error, 1, strict=True)
    # Additional diagnostic distances. They do not tighten the specified task tolerances.
    axis = (orb-grip).normalized()
    gap = []
    for d in DIGITS:
        vertices = surface("Digit." + d + ".L")
        gap.append(min((v-grip).cross(axis).length for v in vertices)-.01625)
    lines.append("DIGIT_RADIAL_GAPS_MM " + " ".join(f"{g*1000:.3f}" for g in gap))


def probe(report):
    # Mutate the in-memory copy only. Every sample uses a newly evaluated depsgraph.
    h = SC.objects["CTRL.Hand.L"]
    def snapshot():
        return (bone("Hand.L").translation.copy(), surface("Arm.Skin.L"), surface("Palm.L"),
                surface("Digit.Index.L"), centre("Staff.Handle"), centre("Bracket.Pin"),
                centre("Pendulum.Eyelet"), centre("SunPearl"))

    initial = snapshot()
    end = obj("Rig.SandKeeper").pose.bones["Index.03.L"]
    ray = (end.tail-end.head).normalized()
    tip = max(range(len(initial[3])), key=lambda j: (initial[3][j]-end.tail).dot(ray))
    delta = V((.011, -.014, .027))
    h.location += delta
    refresh()
    moved = snapshot()
    wrist = (moved[0]-initial[0]).length
    arm = max((q-p).length for p, q in zip(initial[1], moved[1]))
    palm = max((q-p).length for p, q in zip(initial[2], moved[2]))
    digit = (moved[3][tip]-initial[3][tip]).length
    err = max(((moved[i]-initial[i])-delta).length for i in (0, 4, 5, 6, 7))
    need(err < .00008 and min(wrist, arm, palm, digit) > .020, "Wrist probe failed.")
    info = report["notes"]
    info.append(f"WRIST_MM bone={wrist*1000:.3f} forearm_max={arm*1000:.3f} "
                f"palm_max={palm*1000:.3f} fingertip={digit*1000:.3f} max_error={err*1000:.5f}")
    info.append("MOVED_HANDLE_WORLD " + xyz(moved[4]))
    info.append("MOVED_HINGE_WORLD " + xyz(moved[5]))
    info.append("MOVED_EYELET_WORLD " + xyz(moved[6]))
    finger = SC.objects["Rig.SandKeeper"].pose.bones["Index.02.L"]
    finger.rotation_euler.x += radians(12)
    refresh()
    final = snapshot()
    actual = (final[3][tip]-moved[3][tip]).length
    slip = (final[4]-moved[4]).length
    need(actual > .002 and slip < .00001, "Finger probe failed.")
    info.append(f"FINGER_MM evaluated_index={tip} travel={actual*1000:.3f} "
                f"handle_drift={slip*1000:.6f}")


def make_copy(report):
    _, path, defect = ARGS
    dest = Path(path)
    need(defect in {"valid", "eyes", "pendulum"}, "Unknown variant.")
    need(dest.is_absolute() and dest.suffix.lower() == ".blend" and not dest.exists(),
         "Use a new output filename ending in .blend.")
    # Pivot about the actual wrist origin. Supply the residual translation in world space.
    hand = SC.objects["CTRL.Hand.L"]
    w = hand.matrix_world.translation.copy()
    turn = Matrix.Translation(w) @ Matrix.Rotation(radians(-6), 4, "Y") @ Matrix.Translation(-w)
    residual = LIFTED - turn @ centre("SunPearl")
    if defect == "eyes":
        # The original pupil transforms are frozen while the independent aim handle still moves.
        for side in ("L", "R"):
            eye = SC.objects["Eye." + side]
            initial = eye.matrix_world.copy()
            eye.constraints[0].mute = True
            refresh()
            eye.matrix_world = initial
        refresh()
    if defect == "pendulum":
        SC.objects["Pendulum.Upright"].constraints[0].mute = True
    hand.matrix_world = Matrix.Translation(residual) @ turn @ hand.matrix_world
    SC.objects["CTRL.Sight"].location = LIFTED
    refresh()
    need((centre("SunPearl")-LIFTED).length < .00008, "Example wrist out of reach.")
    bpy.context.preferences.filepaths.save_version = 0
    result = bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, check_existing=True,
                                        relative_remap=False)
    need("FINISHED" in result and dest.is_file(), "Could not save example.")
    report["wrist"] = xyz(point("CTRL.Hand.L"))
    report["sight"] = xyz(point("CTRL.Sight"))
    report["variant"] = defect


def main():
    report = dict(mode=MODE, ok=True, notes=[], lines=[], failed=[], blender=bpy.app.version_string)
    need(bpy.app.version[:2] == (4, 5), "Use Blender 4.5 LTS, tested with 4.5.18.")
    need(MODE in {"read", "audit", "make"}, "Unknown operation.")
    need(SC.unit_settings.system == "METRIC" and SC.unit_settings.scale_length == 1,
         "Keep world units in metres.")
    SC.frame_set(1)
    refresh()
    if MODE == "make":
        make_copy(report)
    else:
        if MODE == "audit":
            audit_source(report)
            refresh()
            target = ORIGINAL
        else:
            need(len(ARGS) in (1, 4), "Expect exactly three world coordinates when overriding.")
            target = V(tuple(map(float, ARGS[1:]))) if len(ARGS) == 4 else LIFTED
        measure(report, target)
        if MODE == "audit":
            probe(report)
    return report


try:
    result = main()
except Exception as e:
    result = dict(mode=MODE, ok=False, error=f"{type(e).__name__} {e}")
print("SK_RESULT " + json.dumps(result, ensure_ascii=True, allow_nan=False), flush=True)

