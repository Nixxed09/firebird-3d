"""Unreal editor pass for the burning west roof in L_LookRoom."""
import unreal as u

MAP = "/Game/Firebird/Maps/L_LookRoom"
DEST = "/Game/Firebird/Materials"
mel = u.MaterialEditingLibrary
eal = u.EditorAssetLibrary

# Stable fissures in the charcoal, with independently pulsing patches of light.
COALS = """
float3 p=Pos;
float2 st=float2(LocalPos.x,LocalPos.y+.87*LocalPos.z);
float grain=dot(Wood.rgb,float3(.3,.55,.15));
float2 uv=st*float2(.072,.36);
uv+=.13*sin(uv.yx*1.4)+.045*sin(uv.yx*5.6)+grain;
float2 cell=floor(uv), f=frac(uv);
float first=9, second=9;
[unroll] for(int y=-1;y<=1;++y){
    [unroll] for(int x=-1;x<=1;++x){
        float2 off=float2(x,y);
        float3 h=frac((cell+off).xyx*float3(.1031,.1030,.0973));
        h+=dot(h,h.yzx+33.33);
        float2 delta=off+.12+.76*frac((h.xx+h.yz)*h.zy)-f;
        float d=dot(delta,delta);
        second=min(second,max(first,d));
        first=min(first,d);
    }
}
float gap=second-first;
float aa=clamp(fwidth(gap),.012,.28);
float crack=(1-smoothstep(.012,.030+aa,gap))*(.075/(.075+aa));
float zone=dot(p,float3(.012,.009,.021))+1.5*sin(p.y*.028+p.z*.06+sin(p.x*.024))+.72*sin(uv.y*1.8+uv.x*.55);
float heat=saturate(.43+.41*sin(zone)+.22*sin(uv.x*1.37+uv.y*.64)-grain*.45);
float pulse=.86+.15*sin(Clock*3.4+zone)+.085*sin(Clock*7.2+uv.y);
float ember=heat*pulse*(.075+.35*exp2(-10*gap)+crack*3.0);
return float3(1.4,.058,.003)*ember+float3(5,1.18,.05)*max(0,ember-.59);
"""


def material(asset, name):
    path = DEST + "/" + name
    mat = eal.load_asset(path) if eal.does_asset_exist(path) else (
        u.AssetToolsHelpers.get_asset_tools().create_asset(name, DEST, u.Material, u.MaterialFactoryNew()))
    mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_nanite", True)
    prefix = "/Game/Scene_Saloon/Assets/MS/3D/" + asset + "/T_" + asset

    def node(cls, x, y, **props):
        obj = mel.create_material_expression(mat, cls, x, y)
        for key, val in props.items():
            obj.set_editor_property(key, val)
        return obj

    def shader(code, y, **args):
        pins = []
        for key in args:
            pin = u.CustomInput()
            pin.set_editor_property("input_name", key)
            pins.append(pin)
        out = node(u.MaterialExpressionCustom, -410, y, inputs=pins, code=code,
                   output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
        for key, src in args.items():
            if not mel.connect_material_expressions(src, "", out, key):
                raise RuntimeError("Missing material input " + key)
        return out

    def sample(suffix, x, y, kind):
        tex = eal.load_asset(prefix + suffix)
        virtual = "VIRTUAL_" if tex.get_editor_property("virtual_texture_streaming") else ""
        sampler = getattr(u.MaterialSamplerType, "SAMPLERTYPE_" + virtual + kind)
        return node(u.MaterialExpressionTextureSample, x, y, texture=tex, sampler_type=sampler)

    wood = sample("_D", -1200, -280, "COLOR")
    normal = sample("_N", -780, 630, "NORMAL")
    pos = node(u.MaterialExpressionWorldPosition, -1200, 60)
    clock = node(u.MaterialExpressionTime, -1200, 270)
    space = u.MaterialPositionTransformSource
    local = node(u.MaterialExpressionTransformPosition, -830, 365,
                 transform_source_type=space.TRANSFORMPOSSOURCE_WORLD,
                 transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
    if not mel.connect_material_expressions(pos, "", local, ""):
        raise RuntimeError("Missing world position for timber grain")
    ash = shader("""float soot=.5+.5*sin(dot(Pos,float3(.021,.014,.019))+Wood.r*4);
        return Wood.rgb*lerp(float3(.055,.059,.067),float3(.49,.32,.22),soot)
             + float3(.012,.011,.01);""", -220, Wood=wood, Pos=pos)
    glow = shader(COALS, 160, Pos=pos, Wood=wood, Clock=clock, LocalPos=local)
    rough = node(u.MaterialExpressionConstant, -380, 490, r=.91)
    for src, prop in [(ash, u.MaterialProperty.MP_BASE_COLOR), (normal, u.MaterialProperty.MP_NORMAL),
                      (glow, u.MaterialProperty.MP_EMISSIVE_COLOR), (rough, u.MaterialProperty.MP_ROUGHNESS)]:
        if not mel.connect_material_property(src, "", prop):
            raise RuntimeError("Missing material output " + str(prop))
    mel.recompile_material(mat)
    if not eal.save_loaded_asset(mat, only_if_is_dirty=False):
        raise RuntimeError("Cannot save " + path)
    return mat


def apply():
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    beam = "Ind_Sup_Beam_Wood_Old_04"
    plank = "Ind_Con_Supplies_Plank_wood_Long_01"
    surfaces = {"SM_"+beam: material(beam, "M_FB_EmberBeam"),
                "SM_"+plank: material(plank, "M_FB_EmberPlank")}
    changed = 0
    for actor in actors.get_all_level_actors():
        if not isinstance(actor, u.StaticMeshActor) or actor.get_actor_location().x > -500:
            continue
        comp = actor.static_mesh_component
        mesh = comp.static_mesh
        if mesh and mesh.get_name() in surfaces:
            comp.modify()
            comp.set_material(0, surfaces[mesh.get_name()])
            changed += 1
    if changed != 8:
        raise RuntimeError("Expected eight west timbers, found %s" % changed)
    fire = u.load_asset("/Game/Vefects/Free_Fire/Shared/Particles/NS_Fire_Small")
    existing = {a.get_actor_label(): a for a in actors.get_all_level_actors()}
    points = [(-1128, 99, 203, .46), (-954, 162, 282, .60), (-878, 190, 315, .34),
              (-820, -70, 43, .38), (-700, -329, 44, .46), (-1300, 836, 497, .38)]
    for i, (x, y, z, size) in enumerate(points):
        label = "FB_EmberFlame_%02d" % i
        loc = u.Vector(x, y, z)
        a = existing.get(label) or actors.spawn_actor_from_object(fire, loc, u.Rotator())
        a.set_actor_label(label)
        a.set_folder_path("Fire")
        a.set_actor_location(loc, False, True)
        a.set_actor_scale3d(u.Vector(size, size, size))
    u.log("FB_TIMBER surfaces=%d flames=%d" % (changed, len(points)))


if __name__ == "__main__":
    level = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not level.load_level(MAP):
        raise RuntimeError("Could not load " + MAP)
    apply()
    if not level.save_current_level():
        raise RuntimeError("Could not save " + MAP)
    u.log("FB_TIMBER saved")
