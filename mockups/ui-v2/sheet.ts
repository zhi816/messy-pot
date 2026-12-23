import { loadKit } from '../../src/client/play/scene/assets.ts';
import { Chef } from '../../src/client/play/scene/chef.ts';
import { dishShape, foodShape } from '../../src/client/play/scene/food.ts';
import { Stage } from '../../src/client/play/scene/stage.ts';
import { DEFAULT_LOOK } from '../../src/shared/look.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import catalog from '../../docs/levels/data/catalog.json';
import { type CastV2, dress, loadPieces, newChef, v2Chef } from './cast.ts';
import { portrait } from './photo.ts';

const stage = new Stage(document.querySelector('canvas')!);
const kit = await loadKit();
const g = document.getElementById('g')!;
const add = (url: string, name: string) => {
  g.insertAdjacentHTML('beforeend', `<figure><img src="${url}">${name}</figure>`);
};
const v2 = await loadPieces('./.cache/chef-v2.glb');
const cast = (await (await fetch('./.cache/cast-v2.json')).json()).cast as CastV2[];
const has4 = (await fetch('./.cache/chefs-4.json')).headers.get('content-type')?.includes('json');
const f = has4 ? 'chefs-4' : 'chefs-new';
const v3 = await loadPieces(`./.cache/${f}.glb`);
const meta = await (await fetch(`./.cache/${f}.json`)).json();
for (const s of Object.keys(meta.palettes)) {
  const c = new Chef(stage, kit, DEFAULT_LOOK);
  dress(c, newChef(v3, meta.palettes, s));
  add(portrait(stage, c, 220, 220), `new ${s}`);
}
for (const s of cast) {
  const c = new Chef(stage, kit, DEFAULT_LOOK);
  dress(c, v2Chef(v2, s));
  add(portrait(stage, c, 220, 220), `v2 ${s.name}`);
}
for (const n of ['counter','board','stove_pot','stove_pan','sink','plates','crate_tomato','pass','pass_bell','awning','bin','wall','wall_window','wall_shelf','divider','step','plinth'])
  add(stage.photo(kit.piece(n, 'alley-diner'), 220), n);
for (const id of Object.keys(catalog.recipes)) { const r = recipeOf(id); add(stage.photo(dishShape(kit, r.container, r.parts), 220), r.name); }
for (const id of Object.keys(catalog.items)) add(stage.photo(foodShape(kit, id), 220), id);
(window as unknown as { done: boolean }).done = true;
