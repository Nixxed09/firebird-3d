"""Rebuild the blue-and-gold feather inlay in Unreal. Uses the kit's worn bronze maps."""
import unreal as u

lib = u.MaterialEditingLibrary
assets = u.EditorAssetLibrary
kit = '/Game/Firebird/ArtKitV01'
folder = kit + '/Materials'
name = 'M_FB_FeatherEnamel'
path = folder + '/' + name
mat = (assets.load_asset(path) if assets.does_asset_exist(path) else
       u.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, u.Material, u.MaterialFactoryNew()))
lib.delete_all_material_expressions(mat)

def node(cls, x, y, **values):
    obj = lib.create_material_expression(mat, cls, x, y)
    for key, val in values.items():
        obj.set_editor_property(key, val)
    return obj

def wire(a, b, slot):
    if not lib.connect_material_expressions(a, '', b, slot):
        raise RuntimeError('Missing input ' + slot)

def out(a, pin, prop):
    if not lib.connect_material_property(a, pin, prop):
        raise RuntimeError('Missing output ' + str(prop))

def sample(suffix, mode, y):
    return node(u.MaterialExpressionTextureSample, -780, y,
                texture=assets.load_asset(kit + '/Textures/Bronze_' + suffix), sampler_type=mode)

uv = node(u.MaterialExpressionTextureCoordinate, -780, -300)
wear = sample('BaseColor', u.MaterialSamplerType.SAMPLERTYPE_COLOR, -100)
rough = sample('Roughness', u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE, 150)
normal = sample('Normal', u.MaterialSamplerType.SAMPLERTYPE_NORMAL, 420)
# Mirrored feather vanes. Derivatives soften narrow chasing at a distance.
shader = '''
float2 p = frac(UV);
float x = abs(p.x - 0.5);
float vane = abs(frac(5.0 * (p.y - 0.64*x + 0.32*x*x)) - 0.5) / 5.0;
float border = abs(min(min(x,0.5-x),min(p.y,1.0-p.y)) - 0.035);
float d = min(border, min(vane, x));
float aa = clamp(max(fwidth(UV.x),fwidth(UV.y)),0.001,0.08);
float filigree = 1.0 - smoothstep(0.005,0.009+aa,d);
float grain = saturate(dot(Wear,float3(0.6,0.3,0.1))*2.5);
float3 enamel = lerp(float3(0.006,0.015,0.034), float3(0.023,0.13,0.19),grain);
float3 gilding = float3(0.94,0.55,0.16)*(0.52+0.48*grain);
return lerp(enamel,gilding,filigree);
'''
inputs = []
for key in ('UV','Wear'):
    pin = u.CustomInput()
    pin.set_editor_property('input_name', key)
    inputs.append(pin)
inlay = node(u.MaterialExpressionCustom, -320, -190, code=shader, inputs=inputs,
             output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)
wire(uv, inlay, 'UV')
wire(wear, inlay, 'Wear')
out(inlay, '', u.MaterialProperty.MP_BASE_COLOR)
out(rough, 'R', u.MaterialProperty.MP_ROUGHNESS)
out(normal, 'RGB', u.MaterialProperty.MP_NORMAL)
metal = node(u.MaterialExpressionConstant, -320, 40, r=0.62)
out(metal, '', u.MaterialProperty.MP_METALLIC)
lib.recompile_material(mat)
if not assets.save_loaded_asset(mat):
    raise RuntimeError('Could not save ' + path)
u.log('FB_ENAMEL saved ' + path)
