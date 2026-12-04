"""Editable black Note Pro presentation model; measured dimensions, reconstructed details.
No PLAUD firmware, original photographs or vendor CAD are embedded.
Run in Blender 4.5: --background --python tools/emulator/build_plaud.py -- --output PATH
"""
import argparse
import json
import math
from pathlib import Path
import sys
import bpy

p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name,color,metal=0,rough=.4):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough;return m
black=mat('PLAUD black anodized aluminum',(.060,.067,.078),.68,.46)
edge=mat('PLAUD satin black edge',(.055,.062,.07),.75,.28)
glass=mat('PLAUD black glass',(.004,.006,.009),.15,.17)
white=mat('PLAUD pale lettering',(.72,.74,.72),.2,.4)
gold=mat('PLAUD charging contacts',(.63,.43,.12),.9,.25)
display=mat('PLAUD_LIVE',(.005,.007,.008))

def box(name,size,location,material,bevel=.5):
 bpy.ops.mesh.primitive_cube_add(size=1,location=location);o=bpy.context.object;o.name=name;o.dimensions=size
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 o.data.materials.append(material)
 if bevel:
  m=o.modifiers.new('Machined radii','BEVEL');m.width=bevel;m.segments=5
  bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=m.name)
 for f in o.data.polygons:f.use_smooth=True
 o.modifiers.new('Corner normals','WEIGHTED_NORMAL');return o

def plane(name,size,location,material):
 bpy.ops.mesh.primitive_plane_add(size=1,location=location);o=bpy.context.object;o.name=name;o.scale=(*size,1);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);return o
font=bpy.data.fonts.load(str(Path(__file__).with_name('fonts')/'DejaVuSans-Bold.ttf'))
def text(name,body,x,y,z,size,material):
 c=bpy.data.curves.new(name,'FONT');c.body=body;c.size=size;c.align_x='CENTER';c.font=font;c.resolution_u=4
 o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.location=(x,y,z);o.data.materials.append(material);return o

# Continuous rounded front with ten broad flutes, rather than separate key-like ribs.
def boundary(y):
 if y < -38.6:return 22.85+math.sqrt(max(0,4.2**2-(y+38.6)**2))
 if y > 41.8:return 26.05+math.sqrt(max(0,1.0-(y-41.8)**2))
 return 27.05

def surface(x,y):
 if y>=27.6:return 1.37
 ripple=1.19+.23*math.cos(2*math.pi*(x+27.05)/5.41)
 return ripple
verts=[];faces=[];nx=240;ny=160
for j in range(ny+1):
 y=-42.8+85.6*j/ny;limit=boundary(y)
 for i in range(nx+1):
  x=-limit+2*limit*i/nx;verts.append((x,y,surface(x,y)))
for j in range(ny):
 for i in range(nx):
  v=j*(nx+1)+i;faces.append((v,v+1,v+nx+2,v+nx+1))
outline=list(range(nx+1))+[j*(nx+1)+nx for j in range(1,ny+1)]+[ny*(nx+1)+i for i in range(nx-1,-1,-1)]+[j*(nx+1) for j in range(ny-1,0,-1)]
back=[]
for i in outline:
 x,y,_=verts[i];back.append(len(verts));verts.append((x,y,-1.495))
for i in range(len(outline)):
 n=(i+1)%len(outline);faces.append((outline[i],back[i],back[n],outline[n]))
faces.append(tuple(reversed(back)))
mesh=bpy.data.meshes.new('Continuous fluted aluminum');mesh.from_pydata(verts,[],faces);mesh.update()
body=bpy.data.objects.new('Body',mesh);bpy.context.collection.objects.link(body);body.data.materials.append(black)
for face in body.data.polygons:face.use_smooth=True
box('TopGlass',(54.0,14.95,.10),(0,35.18,1.43),glass,.045)
bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=4.05,depth=.065,location=(17.0,35.15,1.495));button=bpy.context.object;button.name='RecordButton';button.data.materials.append(black)
bpy.ops.mesh.primitive_torus_add(major_radius=4.10,minor_radius=.055,location=(17,35.15,1.50));bpy.context.object.name='RecordButtonRing';bpy.context.object.data.materials.append(edge)
plane('Display',(29,12),(-6,35.2,1.49),display)
# The official wordmark is converted to flat mesh runs, retaining its distinctive A/dot.
# The supplied PNG stays byte-for-byte unchanged; no owner photo is embedded.
image=bpy.data.images.load(str(Path(__file__).parents[1]/'plaud_ui/plaud-wordmark.png'))
pixels=list(image.pixels);iw,ih=image.size;step=3
markverts=[];markfaces=[];width=11.6;height=width*ih/iw
for row in range(0,ih,step):
 run=None
 for col in range(0,iw+step,step):
  filled=col<iw and pixels[(row*iw+col)*4]<.25
  if filled and run is None:run=col
  if not filled and run is not None:
   # Rotate the printed wordmark counter-clockwise on the lower-left flute.
   x0=(run/iw-.5)*width;x1=(min(col,iw)/iw-.5)*width
   y0=(row/ih-.5)*height;y1=(min(row+step,ih)/ih-.5)*height
   indices=[]
   for xx,yy in ((x0,y0),(x1,y0),(x1,y1),(x0,y1)):
    x=-21.4-yy;y=-29+xx;indices.append(len(markverts));markverts.append((x,y,surface(x,y)+.015))
   markfaces.append(tuple(indices));run=None
mesh=bpy.data.meshes.new('Official PLAUD wordmark geometry');mesh.from_pydata(markverts,[],markfaces);mesh.update()
brand=bpy.data.objects.new('PLAUD Front Wordmark',mesh);bpy.context.collection.objects.link(brand)
brand.data.materials.append(mat('PLAUD dark etched branding',(.012,.015,.017),.1,.55))
text('Rear PLAUD','PLAUD',0,-24,-1.51,3.8,white).rotation_euler.x=math.pi
for x in (-5,0,5):
 box('ChargingContact_'+str(x),(2,2,.10),(x,-35,-1.5),gold,.03)
text('Rear model','NOTE PRO',0,-29,-1.51,1.6,white).rotation_euler.x=math.pi
# GLTF converts Blender Z-up to the viewer's Y-up; millimetres match ADV assets.
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(a.output/'plaud-note-pro.blend'))
for o in list(bpy.data.objects):
 if o.type=='FONT':
  bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.convert(target='MESH');o.select_set(False)
bpy.ops.export_scene.gltf(filepath=str(a.output/'plaud-note-pro.glb'),export_format='GLB',export_apply=True)
(a.output/'model.json').write_text(json.dumps({'model':'Plaud Note Pro','color':'black','dimensions_mm':[54.1,85.6,2.99],
 'source':'Ten continuous flutes and official front wordmark reconstructed from manufacturer front views; not vendor CAD. Fine details await unboxing.',
 'reference':'https://www.plaud.ai/pages/plaud-note-pro','nodes':['Body','Display','RecordButton'],
 'simulation':'functional only; no PLAUD firmware or physical recording control','license':'MIT geometry; included DejaVu font license applies'},indent=2)+'\n')
print('PLAUD_MODEL_COMPLETE')
