"""Write assets/glb/manifest.json: what is in every game GLB (nodes, extras, pivots, footprints, triangles, sizes)."""
import json, os, struct

HERE = os.path.dirname(os.path.abspath(__file__))
DST = os.path.join(HERE, '..', '..', 'assets', 'glb')
OUT = os.path.join(HERE, 'out')

def gltf_json(path):
    with open(path, 'rb') as f:
        data = f.read()
    n = struct.unpack_from('<I', data, 12)[0]
    return json.loads(data[20:20 + n])

def nodes(path):
    g = gltf_json(path)
    res = []
    for nd in g.get('nodes', []):
        if 'extras' in nd or ('name' in nd and 'mesh' not in nd):
            res.append(dict(name=nd.get('name'), pivot=[round(v, 4) for v in nd.get('translation', [0, 0, 0])],
                            rotation=nd.get('rotation'), extras=nd.get('extras', {})))
    return res, g.get('extensionsUsed', [])

def tris(path):
    g = gltf_json(path)
    return {nd['name']: g['accessors'][g['meshes'][nd['mesh']]['primitives'][0]['indices']]['count'] // 3 for nd in g['nodes'] if 'mesh' in nd}

def load(name):
    p = os.path.join(OUT, name)
    return json.load(open(p)) if os.path.exists(p) else {}

# facts from the build logs in ./out; whatever was not rebuilt this time keeps what the last manifest said about it
MAN = os.path.join(DST, 'manifest.json')
old = json.load(open(MAN))['files'] if os.path.exists(MAN) else {}

files = {
    'characters/chef.glb': 'Every chef part (all variants). Assemble by userData group/cat/var; colour by userData.slot.',
    'characters/chefs.glb': 'Second-generation chefs (hair, hat, face, clothes as one set each). Assemble by userData group/cat/var; colours in chefs.json.',
    'characters/dolls.glb': 'Fourth look (samples, not in the game yet). Same rules as chefs.glb, plus cat hairbare = the full hairdo for a bare head; hair = the one worn under headwear.',
    'characters/dolls-lite.glb': 'dolls.glb with about a third of the triangles, for the game; same nodes, same dolls.json.',
    'kitchen/kitchen-kit.glb': 'Modular kitchen pieces, one node each, 1 tile = 0.75 m. Colour by palette slot per venue.',
    'kitchen/kitchen-sample.glb': 'The sample 9x6 kitchen assembled from the kit, merged into one mesh (preview / benchmark only).',
    'ingredients/items.glb': 'Ingredients raw/cut/cooked/burnt, plate, bowl, soup fill, smoke and steam.',
    'ingredients/foods.glb': 'Fourth look (samples, not in the game yet): same node names, sizes and slot decoding as items.glb, plus COLOR_0.b = blend and gloss per slot. Also three finished dishes (dish_*) and their empty bowls and plate (ware_*).',
    'ingredients/foods-lite.glb': 'foods.glb for the game: about 490 triangles per ingredient, 1100-1400 per dish, nothing underneath (the camera looks down); same nodes, same foods.json.',
    'dining/dining.glb': 'Guest side of the shop (samples, not in the game yet): tables, seats, shop doors and floor tiles, one node each, origin on the floor in the middle of its own tiles, front of a seat = +Z towards its table. Colours, door leaves and floors per venue in dining.json.',
    'dining/dining-lite.glb': 'dining.glb for the game: 200-750 triangles per piece, 10-26 per floor tile, faces a camera above 22 degrees never sees are left out; same nodes, same dining.json.',
}
man = dict(
    version=1,
    units='metres; glTF +Y up; front of every piece faces +Z (towards the camera)',
    tile=0.75, counterHeight=0.46, counterTop=0.52,
    compression='EXT_meshopt_compression + KHR_mesh_quantization (gltfpack 1.3.0: -cc -kn -ke). three.js: GLTFLoader.setMeshoptDecoder(MeshoptDecoder). '
                'Quantized positions are Uint16 with the dequantize transform on the mesh node: convert to Float32 before merging or applyMatrix4.',
    materials='none in the files. Use one MeshStandardMaterial({vertexColors:true}) per family; roughness 0.4 chefs/items, 0.68 kitchen.',
    animations='none baked: idle, walk, carry, chop, wash, wave are procedural on the part groups (see art/preview/app.js class Chef).',
    files={},
)
for rel, note in files.items():
    p = os.path.join(DST, rel)
    if not os.path.exists(p):
        continue
    nd, ext = nodes(p)
    man['files'][rel] = dict(old.get(rel, {}), bytes=os.path.getsize(p), note=note, extensions=ext, nodes=nd)

chef = load('chef.json')
if chef:
    man['files']['characters/chef.glb'].update(
        triangles_all_variants=sum(chef['tris'].values()),
        triangles_per_part=chef['tris'],
        groups='body (origin, root), head, eyes, armL, armR, legL, legR, prop (held items). Parent head/eyes/arms/legs to body at their pivot.',
        pivots_glTF={k: [v[0], v[2], -v[1]] for k, v in chef['pivots'].items()},
        palette_slots='skin, hair, hairdark, hat, outfit, apron, apronDark, accent, leaf, white, ink, ... (see art/preview/app.js SKIN/HAIR/HAT/OUTFIT/APRON/ACCENT/FIXED)',
        hand_anchor='held item origin at body-local (0, 0.24, 0.27) in glTF axes (arms swing forward to meet it)')
kit = load('kit.json')
if kit:
    man['files']['kitchen/kitchen-kit.glb'].update(colour=kit['colour'], slots=kit['slots'], venues=kit['venues'], pieces=kit['pieces'],
                                                  rotations='rotate around +Y so the door faces into the room: south 0, east +90, west -90, north 180 (degrees)',
                                                  anchors='anchorTop = height (m) where a held item is placed on that piece; null = not a station')
kitchen = load('kitchen.json')
if kitchen:
    man['files']['kitchen/kitchen-sample.glb'].update(layout=kitchen['layout'], legend=kitchen['kinds'])
items = load('items.json')
if items:
    man['files']['ingredients/items.glb'].update(colour='COLOR_0.g = slot / 63 into the slots list below; COLOR_0.r = 1',
                                                slots=items['slots'], palette=items['palette'], soupColours=items['soups'], items=items['items'])
chefs = load('chefs.json')
if chefs:
    man['files']['characters/chefs.glb'].update(looks=list(chefs['palettes']), colour='COLOR_0 = (occlusion, mix from slot to slot2, 0); palettes per look are in characters/chefs.json',
                                                preview='art/preview/chefs.js assembles, dresses and animates them')
dolls = load('dolls.json')
if dolls:
    man['files']['characters/dolls.glb'].update(looks=list(dolls['palettes']), triangles_dressed=dolls['tris_dressed'], colour='COLOR_0 = (occlusion, mix from slot to slot2, 0); palettes and gloss per look are in characters/dolls.json',
                                                preview='art/preview/dolls.html')
foods = load('foods.json')
if foods:
    man['files']['ingredients/foods.glb'].update(colour='COLOR_0 = (occlusion, slot / 63, blend from slot to blend[slot]); slots, palette, blend and gloss are in ingredients/foods.json', items=foods['items'])
dining = load('dining.json')
if dining:
    man['files']['dining/dining.glb'].update(colour='COLOR_0 = (occlusion, slot / 63, blend from slot to blend[slot]); slots, palette, venues, blend, gloss and seats (which seat stands at which table) are in dining/dining.json', items=dining['items'])
for name in ('characters/dolls-lite', 'ingredients/foods-lite', 'dining/dining-lite'):
    p = os.path.join(OUT, os.path.basename(name) + '.glb')
    if os.path.exists(p):
        man['files'][name + '.glb']['triangles'] = tris(p)
json.dump(man, open(MAN, 'w'), indent=1, ensure_ascii=False)
print('manifest', sum(f['bytes'] for f in man['files'].values()), 'bytes in', len(man['files']), 'files')
