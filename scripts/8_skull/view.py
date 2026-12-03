"""blender -b --python view.py -- outprefix  : workbench renders of the raw source skull (or of a .blend given before --python, with --cur)."""
import bpy, sys, os, math, colorsys, numpy as np
from mathutils import Vector, Matrix
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..", "refs")


def shot(path, c, d, up, size, res=1000):
    """orthographic shot looking at c from direction d (metres)"""
    sc = bpy.context.scene; cam = bpy.data.objects.get("V_") or bpy.data.objects.new("V_", bpy.data.cameras.new("V_"))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"; cam.data.ortho_scale = size; cam.data.clip_start = .001; cam.data.clip_end = 10
    z = Vector(d).normalized(); x = Vector(up).cross(z).normalized(); y = z.cross(x)
    cam.matrix_world = Matrix((x, y, z)).transposed().to_4x4(); cam.location = Vector(c) + z * 1.0
    sc.camera = cam; r = sc.render; r.engine = "BLENDER_WORKBENCH"; r.resolution_x = r.resolution_y = res; r.filepath = path
    s = sc.display.shading; s.light = "STUDIO"; s.color_type = "OBJECT"; s.show_cavity = True; s.cavity_type = "BOTH"; s.show_shadows = False
    r.image_settings.file_format = "PNG"; bpy.ops.render.render(write_still=True)


def color(o, i):
    o.color = (*colorsys.hsv_to_rgb((i * .618) % 1, .35, .85), 1)


VIEWS = {"front": ((0, -1, 0), (0, 0, 1)), "left": ((1, 0, 0), (0, 0, 1)), "q": ((.7, -.75, .15), (0, 0, 1)), "base": ((0, 0, -1), (0, -1, 0)), "top": ((0, 0, 1), (0, -1, 0)), "back": ((0, 1, 0), (0, 0, 1))}
if __name__ == "__main__" and "--raw" in sys.argv:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.world = bpy.data.worlds.new("W"); i = 0
    sys.path.insert(0, H + "/../../testing_25_11_2026_5_torso/scripts"); import torso_load as TL
    L = [(R + "/bp3d4/", l.rstrip("\n").split("\t")) for l in open(R + "/bp3d4/MANIFEST.tsv")] + [(R + "/a3/teeth/", l.rstrip("\n").split("\t")) for l in open(R + "/a3/teeth/MANIFEST.tsv") if l.split("\t")[0].endswith("tooth")]
    for p, (n, f) in L:
        if f == "FJ3201": continue
        V, F = TL.read_obj(p + f + ".obj"); me = bpy.data.meshes.new(n); me.from_pydata((V / 1000).tolist(), [], F); me.polygons.foreach_set("use_smooth", [True] * len(F))
        o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); color(o, i); i += 1
    for k, (d, up) in VIEWS.items(): shot(sys.argv[-1] + k + ".png", (0, -.085, 1.525), d, up, .24)
