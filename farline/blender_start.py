"""Build the Farline starter scene in Blender: both characters, toon shading, ink outlines, a camera and light."""
import bpy, math, os
D=os.path.join(os.path.expanduser("~"),"Documents","Farline"); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def emit(name,col,cull=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.use_backface_culling=cull; n=m.node_tree; n.nodes.clear(); e=n.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value=(*col,1); o=n.nodes.new("ShaderNodeOutputMaterial"); n.links.new(e.outputs[0],o.inputs[0]); return m
INK=emit("Ink line",(.006,.005,.006),True)
def step(n,shader,stops,x,y):
    s=n.nodes.new("ShaderNodeShaderToRGB"); r=n.nodes.new("ShaderNodeValToRGB"); s.location=(x,y); r.location=(x+180,y); r.color_ramp.interpolation="CONSTANT"; k=max(1,stops[-1][0]*1.25); stops=[(p/k,c) for p,c in stops]; el=r.color_ramp.elements
    for i,(p,c) in enumerate(stops):
        e=el[i] if i<len(el) else el.new(p); e.position=p; e.color=(c,c,c,1)
    v=n.nodes.new("ShaderNodeMath"); v.operation="DIVIDE"; v.inputs[1].default_value=k
    n.links.new(shader.outputs[0],s.inputs[0]); n.links.new(s.outputs[0],v.inputs[0]); n.links.new(v.outputs[0],r.inputs[0]); return r
def toon(m,metal):
    """Swap a plain imported material for flat two-tone paint, with a hard highlight on metal."""
    n=m.node_tree; b=next((x for x in n.nodes if x.type=="BSDF_PRINCIPLED"),None)
    if not b or b.inputs["Emission Strength"].default_value>0 and max(b.inputs["Emission Color"].default_value[:3])>.1: return
    src=b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None; col=tuple(b.inputs["Base Color"].default_value); out=next(x for x in n.nodes if x.type=="OUTPUT_MATERIAL")
    d=n.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value=(1,1,1,1); r=step(n,d,[(0,.45),(.16,1)],-400,300)
    mul=n.nodes.new("ShaderNodeMix"); mul.data_type="RGBA"; mul.blend_type="MULTIPLY"; mul.inputs[0].default_value=1; mul.inputs[6].default_value=col
    if src: n.links.new(src,mul.inputs[6])
    n.links.new(r.outputs[0],mul.inputs[7]); last=mul.outputs[2]
    if metal:
        g=n.nodes.new("ShaderNodeBsdfAnisotropic"); g.inputs["Roughness"].default_value=.32; h=step(n,g,[(0,0),(.9,.5)],-400,-100); a=n.nodes.new("ShaderNodeMix"); a.data_type="RGBA"; a.blend_type="ADD"; a.inputs[0].default_value=1; n.links.new(last,a.inputs[6]); n.links.new(h.outputs[0],a.inputs[7]); last=a.outputs[2]
    e=n.nodes.new("ShaderNodeEmission"); n.links.new(last,e.inputs[0]); n.links.new(e.outputs[0],out.inputs[0]); n.nodes.remove(b)
def load(f,label,x,y=0,turn=0,hide=False):
    c=bpy.data.collections.new(label); sc.collection.children.link(c); before=set(bpy.data.objects); mats=set(bpy.data.materials); bpy.ops.import_scene.gltf(filepath=os.path.join(D,"models",f)); new=[o for o in bpy.data.objects if o not in before]
    root=bpy.data.objects.new(label+" (move me)",None); root.empty_display_size=.35; c.objects.link(root)
    for m in set(bpy.data.materials)-mats: toon(m,"seven" in f)
    for o in new:
        for k in list(o.users_collection): k.objects.unlink(o)
        c.objects.link(o)
        if not o.parent: o.parent=root
        if o.type=="MESH":
            o.data.materials.append(INK); s=o.modifiers.new("Ink outline","SOLIDIFY"); s.thickness=.006; s.offset=1; s.use_flip_normals=True; s.material_offset=1; s.use_rim=False
    root.location=(x,y,0); root.rotation_euler=(0,0,turn); c.hide_render=c.hide_viewport=hide; return new
n=[load("iri.glb","Iri",-.55),load("seven.glb","Seven",.55,.1,-.2),load("seven_open.glb","Seven, wings open",0,3.2,0,True)]
bpy.ops.mesh.primitive_plane_add(size=80); g=bpy.context.object; g.name="Ground"; g.data.materials.append(emit("Paper ground",(.42,.385,.31)))
w=bpy.data.worlds.new("Paper sky"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.62,.58,.47,1); w.node_tree.nodes["Background"].inputs[1].default_value=1
lp=w.node_tree.nodes.new("ShaderNodeLightPath"); w.node_tree.links.new(lp.outputs["Is Camera Ray"],w.node_tree.nodes["Background"].inputs[1])  # the sky is only a backdrop; the sun does the lighting
l=bpy.data.lights.new("Key light","SUN"); l.energy=3; l.angle=0; l.use_shadow=False; o=bpy.data.objects.new("Key light",l); o.rotation_euler=(math.radians(48),0,math.radians(-38)); sc.collection.objects.link(o)
cam=bpy.data.cameras.new("Camera"); cam.lens=50; o=bpy.data.objects.new("Camera",cam); o.location=(0,-5.2,1.25); o.rotation_euler=(math.radians(87),0,0); sc.collection.objects.link(o); sc.camera=o
ids=[e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items]; sc.render.engine=next(e for e in ids if "EEVEE" in e); sc.view_settings.view_transform="Standard"; sc.render.resolution_x=1280; sc.render.resolution_y=720; sc.render.fps=24; sc.frame_end=192
sc.render.filepath=os.path.join(D,"first_look.png"); sc.render.image_settings.file_format="PNG"
for s in bpy.data.screens:
    for a in s.areas:
        if a.type=="VIEW_3D": a.spaces[0].shading.type="RENDERED"; a.spaces[0].region_3d.view_perspective="CAMERA"
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D,"farline_start.blend")); bpy.ops.render.render(write_still=True); print("BUILT",[len(x) for x in n],sc.render.engine)
