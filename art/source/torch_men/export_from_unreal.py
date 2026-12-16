import unreal, os
OUT='C:/FBExport/out/'
reg=unreal.AssetRegistryHelpers.get_asset_registry(); reg.scan_paths_synchronous(['/Game'],True)
n=0;bad=[]
order=['SkeletalMesh','StaticMesh','Texture2D']
L=[a for a in reg.get_assets_by_path('/Game',True) if str(a.asset_class_path.asset_name) in order]
L.sort(key=lambda a:order.index(str(a.asset_class_path.asset_name)))
for a in [a for a in L if str(a.asset_class_path.asset_name)!='Texture2D' or 'Saddle' in str(a.asset_name) or 'Antique' in str(a.asset_name)]:
    cls=str(a.asset_class_path.asset_name)
    if cls not in('SkeletalMesh','AnimSequence','StaticMesh','Texture2D'): continue
    unreal.log('FB_AT '+cls+' '+str(a.package_name))
    o=a.get_asset()
    if not o or os.path.exists(OUT+str(a.asset_name)+'.fbx') or os.path.exists(OUT+str(a.asset_name)+'.tga'): bad.append(str(a.package_name)); continue
    t=unreal.AssetExportTask(); t.object=o; t.automated=True; t.prompt=False; t.replace_identical=True
    t.filename=OUT+str(a.asset_name)+('.tga' if cls=='Texture2D' else '.fbx')
    if cls!='Texture2D':
        op=unreal.FbxExportOption(); op.ascii=False; op.collision=False; op.level_of_detail=False; op.vertex_color=True; op.map_skeletal_motion_to_root=False
        t.options=op
        t.exporter={'SkeletalMesh':unreal.SkeletalMeshExporterFBX,'AnimSequence':unreal.AnimSequenceExporterFBX,'StaticMesh':unreal.StaticMeshExporterFBX}[cls]()
    else: t.exporter=unreal.TextureExporterTGA()
    ok=unreal.Exporter.run_asset_export_task(t); n+=ok
    if not ok: bad.append(cls+' '+str(a.asset_name))
unreal.log(f'FB_EXPORT_DONE {n} bad={bad}')
