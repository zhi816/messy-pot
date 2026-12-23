import { loadKit } from '../../src/client/play/scene/assets.ts';
import { Chef } from '../../src/client/play/scene/chef.ts';
import { dishShape, foodShape } from '../../src/client/play/scene/food.ts';
import { Stage } from '../../src/client/play/scene/stage.ts';
import { DEFAULT_LOOK } from '../../src/shared/look.ts';
import { recipeOf } from '../../src/shared/recipes.ts';
import catalog from '../../docs/levels/data/catalog.json';
import { dress, loadPieces, newChef } from './cast.ts';
import { portrait } from './photo.ts';

const stage = new Stage(document.querySelector('canvas')!);
const kit = await loadKit();
const g = document.getElementById('g')!;
const add = (url: string, name: string) => {
  g.insertAdjacentHTML('beforeend', `<figure><img src="${url}">${name}</figure>`);
};
const pieces = await loadPieces('./.cache/chefs.glb');
const meta = await (await fetch('./.cache/chefs.json')).json();
for (const s of Object.keys(meta.palettes)) {
  const c = new Chef(stage, kit, DEFAULT_LOOK);
  dress(c, newChef(pieces, meta.palettes, s));
  add(portrait(stage, c, 220, 220), s);
}
for (const n of ['counter','board','stove_pot','stove_pan','sink','plates','crate_tomato','pass','pass_bell','awning','bin','wall','wall_window','wall_shelf','divider','step','plinth'])
  add(stage.photo({ shape: kit.piece(n, 'alley-diner') }, 220).url, n);
for (const id of Object.keys(catalog.recipes)) { const r = recipeOf(id); add(stage.photo({ shape: dishShape(kit, r.container, r.parts) }, 220).url, r.name); }
for (const id of Object.keys(catalog.items)) add(stage.photo({ shape: foodShape(kit, id) }, 220).url, id);
(window as unknown as { done: boolean }).done = true;
