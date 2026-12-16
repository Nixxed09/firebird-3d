# After the bake: add the broad colour the bake job has no kind for. Run by forge.ps1 -Texture, only when a
# material asks for it in the build script:   CASE["repaint"] = "case"
#   blender -b <textured/asset.blend> --python repaint.py
#
# Kinds   case    case-hardened steel: drifting patches of grey, straw, blue and plum
#         figure  broad dark figure along a piece of walnut, over the bake's fine grain
#         patina  brass: brown tarnish in soft patches
#         bronze  very old bronze: the same, with a little green where it has stood in the wet
# Every texel keeps the light and dark the bake gave it (dirt, worn edges); only its tint changes. Glow and
# every material that does not ask are copied through unchanged.
#
# It also calms the bake's hammered bump on metal (to METAL_BUMP of its strength): at full strength a machined
# gun barrel reads as beaten iron. Rewrites <asset>_albedo.png, <asset>_normal.png and the .blend.
import os, sys
import bpy
import numpy as np

METAL_BUMP = 0.22
sys.dont_write_bytecode = True
mats = [m for m in bpy.data.materials if m.use_nodes and m.node_tree.nodes.get("atlas_albedo")]
asked = [m for m in mats if m.get("repaint")]
if not asked:
    print("REPAINT_OK nothing asked")
    sys.exit(0)
albedo = mats[0].node_tree.nodes["atlas_albedo"].image
W, H = albedo.size
target = bpy.data.images.new("repainted", W, H, alpha=True)
target.generated_color = (0, 0, 0, 0)

STOPS = {
    "case": (34.0, (1, 1, 1), [(0.30, (0.42, 0.62, 1.15)), (0.42, (0.85, 0.92, 1.05)), (0.52, (1.05, 1.0, 0.95)),
                               (0.62, (1.45, 1.08, 0.66)), (0.72, (0.80, 0.58, 0.62))]),
    "figure": (1.0, (5.0, 60.0, 60.0), [(0.34, (0.42, 0.38, 0.36)), (0.47, (0.95, 0.92, 0.90)), (0.62, (1.18, 1.14, 1.06)), (0.72, (0.72, 0.68, 0.64))]),
    "bronze": (20.0, (1, 1, 1), [(0.30, (0.50, 0.42, 0.36)), (0.44, (0.86, 0.80, 0.74)), (0.60, (1.06, 1.02, 0.98)), (0.68, (0.80, 0.84, 0.78)), (0.75, (0.50, 0.92, 0.95))]),
    "patina": (26.0, (1, 1, 1), [(0.32, (0.48, 0.40, 0.34)), (0.46, (0.86, 0.82, 0.76)), (0.60, (1.05, 1.03, 1.0))]),
}
undo = []
for m in mats:
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    old = out.inputs["Surface"].links[0].from_socket
    made = []

    def new(t):
        n = nt.nodes.new(t)
        made.append(n)
        return n
    src = new("ShaderNodeTexImage")
    src.image = albedo
    colour = src.outputs["Color"]
    if m.get("repaint") in STOPS:
        scale, stretch, stops = STOPS[m["repaint"]]
        tc, mp, no, rp, mx = (new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeMapping", "ShaderNodeTexNoise", "ShaderNodeValToRGB", "ShaderNodeVectorMath"))
        mp.inputs["Scale"].default_value = stretch
        no.inputs["Scale"].default_value = scale
        no.inputs["Detail"].default_value = 3.0
        no.inputs["Roughness"].default_value = 0.5
        no.inputs["Distortion"].default_value = 0.8
        el = rp.color_ramp.elements
        while len(el) > 1:
            el.remove(el[-1])
        el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1.0)
        for p, c in stops[1:]:          # new() keeps the list in order
            el.new(p).color = (*c, 1.0)
        mx.operation = "MULTIPLY"
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], no.inputs["Vector"])
        nt.links.new(no.outputs["Fac"], rp.inputs["Fac"])
        nt.links.new(colour, mx.inputs[0])
        nt.links.new(rp.outputs["Color"], mx.inputs[1])
        colour = mx.outputs["Vector"]
    em = new("ShaderNodeEmission")
    nt.links.new(colour, em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    tg = new("ShaderNodeTexImage")
    tg.image = target
    nt.nodes.active = tg
    for n in nt.nodes:
        n.select = n == tg
    undo.append((nt, out, old, made))

s = bpy.context.scene
s.render.engine = "CYCLES"
s.cycles.device = "CPU"
s.cycles.samples = 1
s.cycles.use_denoising = False
s.render.bake.margin = max(2, W // 256)
s.render.bake.use_clear = False
obs = [o for o in bpy.data.collections["Asset"].objects if o.type == "MESH" and o.data.materials]
for o in obs:
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="EMIT")
for nt, out, old, made in undo:
    nt.links.new(old, out.inputs["Surface"])
    for n in made:
        nt.nodes.remove(n)
    nt.nodes.active = nt.nodes["atlas_albedo"]
folder = os.path.dirname(bpy.data.filepath)


def write(image, source):
    """Save `source`'s pixels as `image`'s file and make `image` (which the materials use) read them."""
    path = os.path.join(folder, image.name + ".png")
    if image.packed_file:
        image.unpack(method="REMOVE")
    source.filepath_raw, source.file_format = path, "PNG"
    source.save()
    image.source = "FILE"
    image.filepath = path
    image.reload()
    image.pack()


write(albedo, target)
stem = albedo.name[:-len("_albedo")]
normal, orm = bpy.data.images.get(stem + "_normal"), bpy.data.images.get(stem + "_orm")
if normal and orm:
    n = np.empty(W * H * 4, dtype=np.float32)
    o = np.empty(W * H * 4, dtype=np.float32)
    normal.pixels.foreach_get(n)
    orm.pixels.foreach_get(o)
    n, metal = n.reshape(-1, 4), o.reshape(-1, 4)[:, 2] > 0.5
    v = n[metal, :3] * 2 - 1
    v[:, :2] *= METAL_BUMP
    v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)
    n[metal, :3] = v * 0.5 + 0.5
    soft = bpy.data.images.new("softened", W, H, alpha=False, is_data=True)
    soft.pixels.foreach_set(n.ravel())
    write(normal, soft)
for im in ("repainted", "softened"):
    if bpy.data.images.get(im):
        bpy.data.images.remove(bpy.data.images[im])
bpy.ops.wm.save_mainfile()
print("REPAINT_OK %s" % ", ".join("%s=%s" % (m.name, m["repaint"]) for m in asked))
