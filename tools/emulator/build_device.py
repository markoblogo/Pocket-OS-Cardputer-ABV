"""Blender 4.5: prepare the official ADV assembly for the live emulator viewer.

Run with Blender --background --python this.py -- --reference DIR --output DIR.
Official M5Stack geometry is retained; printed markings are a local reconstruction.
"""
import argparse
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector

parser = argparse.ArgumentParser()
parser.add_argument('--reference', required=True, type=Path)
parser.add_argument('--stamp-texture', type=Path)
parser.add_argument('--output', required=True, type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
args.output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.stl_import(filepath=str(args.reference / 'Cardputer-Adv.stl'))
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.separate(type='LOOSE')
bpy.ops.object.mode_set(mode='OBJECT')
for obj in list(bpy.data.objects):
    if obj.type != 'MESH':
        bpy.data.objects.remove(obj, do_unlink=True)
        continue
    center = sum((obj.matrix_world @ Vector(v) for v in obj.bound_box), Vector()) / 8
    if center.y > 50:
        bpy.data.objects.remove(obj, do_unlink=True)


def material(name, color, roughness=.5, metallic=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metallic
    return mat


white = material('ADV warm white ABS', (.82, .825, .80), .42)
gray = material('ADV charcoal base', (.13, .15, .14), .63)
black = material('Rubber keycaps', (.012, .015, .015), .75)
ink = material('Printed black', (.008, .012, .014), .65)
blue = material('Printed blue', (.035, .28, .48))
orange = material('Printed orange', (.95, .18, .025))
green = material('Printed opt green', (.02, .62, .39))
red = material('STAMP S3A red', (.78, .055, .045))
steel = material('Steel screw heads', (.45, .49, .49), .26, .85)
glass = material('Display glass border', (.006, .008, .01), .2)
lcd = material('LCD_LIVE', (.002, .002, .002), .8)
rotation = Matrix.Rotation(-math.pi / 2, 4, 'Z')
keyboard = next(o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.vertices) == 19572)
source_vertices = [v.co.copy() for v in keyboard.data.vertices]
groups = {f'KEY_{r}_{c}': [] for r in range(4) for c in range(14)}
groups['Key membrane'] = []
for face in keyboard.data.polygons:
    vertices = [source_vertices[i] for i in face.vertices]
    center = sum(vertices, Vector()) / len(vertices)
    row = round(center.x / 7.5)
    col = round((center.y + 37.7) / 5.8)
    cap = (0 <= row < 4 and 0 <= col < 14 and min(v.z for v in vertices) >= 6.15
           and abs(center.x - row * 7.5) < 1.65 and abs(center.y - (-37.7 + col * 5.8)) < 2.7)
    groups[f'KEY_{row}_{col}' if cap else 'Key membrane'].append(list(face.vertices))
for name, faces in groups.items():
    if not faces:
        raise RuntimeError(f'No official geometry assigned to {name}')
    used = sorted({i for face in faces for i in face})
    remap = {old: new for new, old in enumerate(used)}
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([source_vertices[i] for i in used], [], [[remap[i] for i in face] for face in faces])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(black)
    if name.startswith('KEY_'):
        _, r, c = name.split('_')
        obj['row'], obj['col'] = int(r), int(c)
        obj['input_source'] = 'TCA8418 event consumed by guest'
bpy.data.objects.remove(keyboard, do_unlink=True)
for obj in list(bpy.data.objects):
    if obj.type != 'MESH':
        continue
    if not obj.data.materials:
        zmin = min(v.co.z for v in obj.data.vertices)
        if zmin < -8:
            obj.name = 'Official grey base'
            mat = gray
        elif len(obj.data.vertices) == 8810:
            obj.name = 'Official white shell'
            mat = white
        elif len(obj.data.vertices) == 2093:
            obj.name = 'Official Stamp S3A module'
            mat = gray
        elif len(obj.data.vertices) == 133:
            obj.name = 'Official display housing'
            mat = glass
        else:
            obj.name = 'Official side connector'
            mat = black
        obj.data.materials.append(mat)
    obj.data.transform(rotation)
    # Split the CAD's hard edges, retain rounded keycaps and enclosure corners.
    for face in obj.data.polygons:
        face.use_smooth = True
    obj.data.set_sharp_from_angle(angle=math.radians(35))
    if obj.name.startswith('KEY_'):
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.origin_set(type='ORIGIN_GEOMETRY', center='BOUNDS')
        obj.select_set(False)

# The supplied CAD has a raised alignment feature in the Tab legend area.
# Owner photos show a flat production face here; flatten only that small region.
for shell in bpy.data.objects:
    if shell.name == 'Official white shell':
        for vertex in shell.data.vertices:
            x, y, z = vertex.co
            if -41.0 < x < -34.5 and -6.5 < y < -2.0 and z > 6.4:
                vertex.co.z = 7.0

font_path = Path(__file__).with_name('fonts') / 'DejaVuSans-Bold.ttf'
font = bpy.data.fonts.load(str(font_path)) if font_path.exists() else None


def text(name, body, x, y, z, size, mat=ink, align='CENTER'):
    curve = bpy.data.curves.new(name, 'FONT')
    curve.body, curve.align_x, curve.size = body, align, size
    if font:
        curve.font = font
    curve.resolution_u = 3
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = (x, y, z)
    obj.data.materials.append(mat)
    return obj


def plane(name, x, y, z, width, height, mat):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x, y, z))
    obj = bpy.context.object
    obj.name = name
    obj.scale = (width, height, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    return obj


plane('Production Tab surface', -37.7, -4.25, 7.02, 5.6, 4.0, white)

labels = [
    ['esc', '1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '-', '=', 'del'],
    ['tab', 'Q', 'W', 'E', 'R', 'T', 'Y', 'U', 'I', 'O', 'P', '[', ']', '\\'],
    ['fn', 'Aa', 'A', 'S', 'D', 'F', 'G', 'H', 'J', 'K', 'L', ';', "'", 'OK'],
    ['ctrl', 'opt', 'alt', 'Z', 'X', 'C', 'V', 'B', 'N', 'M', ',', '.', '/', '___'],
]
for row in range(4):
    for col in range(14):
        x, y = -37.7 + col * 5.8, -row * 7.5 + 2.3
        special = (row, col) in [(0, 0), (0, 13), (2, 0), (2, 1), (2, 13), (3, 1)]
        mat = white if special else ink
        if special:
            backdrop = blue if (row, col) == (2, 1) else green if (row, col) == (3, 1) else ink if (row, col) == (2, 13) else orange
            plane(f'Label backing {row} {col}', x, y + .75, 7.015, 5.3, 2.9, backdrop)
        text(f'Key legend {row} {col}', labels[row][col], x, y, 7.035, 2.5 if (row,col)==(1,0) else 2.8 if len(labels[row][col]) < 3 else 1.9, mat)
        if row == 0 and 1 <= col <= 12:
            text(f'Shift legend {col}', '!@#$%^&*()_+'[col - 1], x + 1.7, y + 1.1, 7.04, 1.35, blue)
# Blue alternate punctuation matches the physical Shift layer.
for row, col, symbol in [(1,11,'{'),(1,12,'}'),(1,13,'|'),(2,11,':'),(2,12,'"'),(3,10,'<'),(3,11,'>'),(3,12,'?')]:
    x, y = -37.7 + col*5.8, -row*7.5+2.3
    text(f'Alternate legend {row} {col}', symbol, x+1.6, y+1.0, 7.05, 1.35, blue)
for row, col, symbol in [(2, 11, '^'), (3, 10, '<'), (3, 11, 'v'), (3, 12, '>')]:
    x, y = -37.7 + col * 5.8, -row * 7.5 + 2.3
    points = {'^':[(-1.5,-.4),(1.5,-.4),(0,2.1)], 'v':[(-1.5,2.1),(1.5,2.1),(0,-.4)], '<':[(1.2,-.4),(1.2,2.1),(-1.5,.85)], '>':[(-1.2,-.4),(-1.2,2.1),(1.5,.85)]}[symbol]
    mesh=bpy.data.meshes.new(f'Arrow {row} {col}')
    mesh.from_pydata([(x+dx,y+dy,7.025) for dx,dy in points],[],[(0,1,2)])
    obj=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(obj);obj.data.materials.append(orange)

# Removable paper labels are reconstructed, not texture-extracted from owner's photos.
plane('ADV label paper', -31, 19, 10.64, 16.8, 12.6, white)
text('CARDPUTER print', 'CARDPUTER', -31, 22.2, 10.66, 1.5)
text('ADV print', 'ADV', -31, 16.8, 10.66, 5.2)
text('Mic symbol', 'MIC', -31, 11, 10.66, 1.05, orange)
plane('Stamp label paper', 27.8, 16.47, 10.70, 22, 16.2, white)
text('STAMP print', 'STAMP', 22.3, 22.2, 10.72, 1.6)
text('S3A print', 'S3A', 32.6, 21.3, 10.72, 3.3, red)
text('ESP32 module print', 'ESP32-S3FN8', 27.6, 19.1, 10.72, 1.15, red)
text('Module antenna print', '3D-ANT', 31.7, 17.5, 10.72, 1.15)
text('BTN0 print', 'BTN 0', 27.8, 14.0, 10.72, 1.6, ink)
text('USB print', 'USB', 30.1, 10.3, 10.72, 2.1, ink)
for side in [-1, 1]:
    for n in range(8):
        x, y = 27.8 + side * 9.65, 22.3 - n * 1.65
        mat = [blue, blue, red, green, orange, blue, blue, orange][n]
        plane(f'Stamp pin color {side} {n}', x, y, 10.74, 1.65, 1.15, mat)
        text(f'Stamp pin {side} {n}', str([3, 4, 6, 40, 14, 39, 5, 0][n]), x, y - .3, 10.76, .68, white)

if args.stamp_texture:
    # The crop contains only the mass-produced printed label, without EXIF/background.
    marking = bpy.data.materials.new('Stamp reference markings')
    marking.use_nodes = True
    image = bpy.data.images.load(str(args.stamp_texture.resolve()))
    image.pack()
    node = marking.node_tree.nodes.new('ShaderNodeTexImage'); node.image = image
    bsdf = marking.node_tree.nodes.get('Principled BSDF')
    marking.node_tree.links.new(node.outputs['Color'], bsdf.inputs['Base Color'])
    plane('Stamp exact markings', 27.8, 16.47, 10.80, 22, 16.2, marking)

# Emissive screen plane has fixed coordinates and an explicit material name.
plane('LCD_SCREEN', -8.815, 17.05, 9.13, 25.2, 14.175, lcd)
for x in [-29, 12.5]:
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1.65, depth=.5, location=(x, 9, 8.6))
    obj = bpy.context.object
    obj.name = f'Screw {x}'
    obj.data.materials.append(steel)
    # A recessed dark hex is visual only, doesn't change official case geometry.
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=.8, depth=.03, location=(x, 9, 8.86))
    bpy.context.object.data.materials.append(ink)

# The actual G0 button is on the rear edge; this node is the clickable/animated cap.
bpy.ops.mesh.primitive_cube_add(size=1, location=(25, 27.5, 4.7))
go = bpy.context.object
go.name = 'BUTTON_GO'
go.scale = (4.6, 1.1, 3.5)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
go.data.materials.append(white)
bevel = go.modifiers.new('G0 rounded edge', 'BEVEL'); bevel.width = .5; bevel.segments = 3
text('G0 top edge print', 'G0', 25, 25.7, 10.77, .85)
bpy.ops.mesh.primitive_cube_add(size=1, location=(37.2, 27.5, 4.7))
rst = bpy.context.object; rst.name = 'BUTTON_RESET'; rst.scale = (3.4,1.1,3.5)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
rst.data.materials.append(white)
bevel = rst.modifiers.new('Reset rounded edge','BEVEL'); bevel.width=.5; bevel.segments=3
text('Reset top edge print','RST',37.2,25.7,10.77,.85)


# Rear label is reconstructed as editable geometry; no owner photo is embedded.
rear = bpy.data.objects.new('Rear schematic label', None)
bpy.context.collection.objects.link(rear)
rear_objects = []
rear_objects.append(plane('Rear label paper', 0, 0, 9.04, 78, 47, white))
for body, x, y, size, mat in [
    ('STAMP', -29, -15, 2.4, ink), ('S3A', -29, -21, 5.0, red),
    ('ESP32-S3FN8', -29, -24, 1.25, red), ('CARDPUTER ADV', 0, -23, 3.2, ink),
    ('M5', 34, -22, 3.6, blue), ('STACK', 34, -24, 1.3, blue),
    ('1.14 IPS-LCD', 27, -10, 2.4, ink), ('ST7789V2', 27, -13, 1.6, ink),
    ('TCA 8418', -24, -4, 2.0, ink), ('KEY MATRIX 4x14', 1, -8, 1.6, ink),
    ('ES8311', -8, 19, 2.3, ink), ('1W SPEAKER', -29, 18, 1.7, ink),
    ('BAT 1750mAh', 10, 18, 2.3, ink), ('CHG-IC TP4057', -1, 10, 1.6, red),
    ('USB C', -29, 11, 2.2, ink), ('5VIN > 3V3', -25, 6, 1.6, red),
    ('BMI270', -12, 4, 1.5, blue), ('DC/DC SY7088', 22, 8, 1.8, red),
    ('5V OUT', 32, 4, 1.7, red), ('POWER DATA', 31, -17, 1.2, red),
]:
    rear_objects.append(text('Rear '+body, body, x, y, 9.07, size, mat))
for col in range(14):
    x = -17 + col * 2.9
    rear_objects.append(plane('Matrix column '+str(col), x, -1.5, 9.06, .08, 12, ink))
for row in range(4):
    rear_objects.append(plane('Matrix row '+str(row), 1.5, -6+row*3, 9.06, 39, .08, ink))
for obj in rear_objects:
    obj.parent = rear
rear.rotation_euler.y = math.pi

bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.scale_length = .001
# Keep the deliverable .blend useful for offline filming, with a matching camera.
bpy.ops.object.camera_add(location=(35, -72, 112))
camera = bpy.context.object
camera.name = 'Demo camera'
camera.rotation_euler = (Vector((0, 0, 0)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.type, camera.data.ortho_scale = 'ORTHO', 112
bpy.context.scene.camera = camera
for loc, energy, size in [((-35, -30, 95), 1300, 80), ((50, 20, 70), 1000, 60)]:
    bpy.ops.object.light_add(type='AREA', location=loc)
    light = bpy.context.object
    light.data.energy, light.data.shape, light.data.size = energy * 1000, 'DISK', size
    light.rotation_euler = (-light.location).to_track_quat('-Z', 'Y').to_euler()
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 32
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1600, 1000, 100
scene.world = bpy.data.worlds.new('Studio world')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.15, .17, .18, 1)
scene['provenance'] = 'Official M5Stack MIT STL, assembled parts only; reconstructed decals; emulated LCD'
scene['key_travel_mm'] = .65
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(args.output / 'cardputer-adv.blend'))
# Convert text for a portable GLB; the saved Blender source keeps editable text.
for obj in list(bpy.context.scene.objects):
    obj.select_set(False)
for obj in list(bpy.context.scene.objects):
    if obj.type == 'FONT':
        obj.select_set(True); bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target='MESH'); obj.select_set(False)
bpy.ops.export_scene.gltf(filepath=str(args.output / 'cardputer-adv.glb'), export_format='GLB', export_cameras=False, export_lights=False, export_extras=True)
(args.output / 'model.json').write_text(json.dumps({
    'geometry_source': json.loads((args.reference / 'source.json').read_text()),
    'dimensions_mm': [84, 54, 19.6], 'key_nodes': 56, 'lcd_node': 'LCD_SCREEN',
    'go_node': 'BUTTON_GO', 'reset_node': 'BUTTON_RESET',
    'geometry_adjustment': 'Flatten and cover CAD alignment slot in Tab legend area to match production photos',
    'font': 'DejaVu Sans Bold; LICENSE_DEJAVU', 'markings': 'reconstructed from official images and owner reference',
    'license': 'MIT; see M5STACK-LICENSE.txt', 'blender': bpy.app.version_string,
}, indent=2) + '\n')
(args.output / 'LICENSE_DEJAVU.txt').write_bytes((Path(__file__).with_name('fonts') / 'LICENSE_DEJAVU').read_bytes())
(args.output / 'M5STACK-LICENSE.txt').write_bytes((args.reference / 'LICENSE').read_bytes())
print('DEVICE_ASSET_COMPLETE', flush=True)
