// What stands in the two sample shops when they are open. Cells are taken from the level maps and never moved here.
// machines: [kit piece, col, row, yaw, whole piece?]   tables: [dining piece, col, row, yaw]   food: [piece, col, row, height, yaw, scale, dx, dz]
const BOARD = { wood: '#c99c6c', woodDark: '#8d6a4c', board: '#f0e2c8', knife: '#e7edf1', metal: '#d7dde0', metalDark: '#a9b4ba', water: '#a9cfd8', knob: '#d2ac62', plate: '#fbf7ee' };
export const SCENES = {
  '4-1': {
    kit: { ...BOARD, cab: '#a3b39c', cabDoor: '#afbea8', top: '#99704f', baseDark: '#5f5147', bin: '#a3b39c', binLid: '#8b9c86' },
    machines: [['bin', 0, 4, 0, 1], ['crate', 0, 5, 90], ['crate', 0, 6, 90], ['crate', 1, 7, 180], ['board', 3, 7, 180], ['board', 5, 7, 180], ['sink', 10, 4, -90, 1], ['plate_rack', 10, 6, -90]],
    tables: [['table_booth', 2, 2], ['seat_booth', 1, 2, 90], ['seat_booth', 3, 2, -90], ['table_square', 5, 3], ['seat_square', 4, 3, 90], ['table_square', 8, 2], ['seat_square', 7, 2, 90], ['seat_square', 9, 2, -90]],
    food: [['fill_plates', 10, 6, .53], ['fill_plates_few', 10, 5, .52, 0, 1, 0, -.12], ['fill_dough', 0, 5, .565], ['fill_tomato', 0, 6, .565], ['fill_cheese', 1, 7, .565], ['item_tomato_cut', 3, 7, .555], ['fill_pizza_raw', 5, 7, .55], ['fill_pizza', 7, 7, .525], ['fill_pizza_raw', 8, 7, .525], ['fill_pizza', 3, 4, .52], ['fill_pizza', 2, 2, .40], ['fill_pizza', 8, 2, .40]],
    people: [{ who: 'mushroom', at: [1, 2], yaw: 90, sit: 1, order: 'pizza' }, { who: 'egg', at: [3, 2], yaw: -90, sit: 1 }, { who: 'egg', at: [9, 2], yaw: -90, sit: 1, order: 'pizza' }, { who: 'mushroom', at: [5, 1], yaw: 0, walk: 1.2 }, { who: 'egg', at: [2.1, 5.25], yaw: 200, walk: .9 }, { who: 'mushroom', at: [7.6, 6], yaw: 10 }, { who: 'egg', at: [5, 6], yaw: 0 }, { who: 'mushroom', at: [8.7, 5], yaw: 80, walk: 2.2 }],
  },
  '5-1': {
    kit: { ...BOARD, cab: '#81a3b4', cabDoor: '#8fb0c0', top: '#bd9f7b', baseDark: '#5b6468', bin: '#8fb0c0', binLid: '#6d8fa1', stove: '#8fb0c0', stoveTop: '#d9dcd9' },
    machines: [['bin', 0, 4, 0, 1], ['crate', 0, 5, 90], ['crate', 0, 6, 90], ['board', 1, 7, 180], ['board', 3, 7, 180], ['stove_fry', 7, 7, 180, 1], ['stove_fry', 8, 7, 180, 1], ['sink', 9, 5, -90, 1], ['plate_rack', 9, 4, -90], ['plate_rack', 0, 2, 90]],
    tables: [['table_cafe', 2, 2], ['seat_cafe', 2, 1, 0], ['seat_cafe', 2, 3, 180], ['table_cafe', 5, 2], ['seat_cafe', 4, 2, 90], ['seat_cafe', 6, 2, -90], ['table_cafe', 8, 2], ['seat_cafe', 8, 1, 0]],
    food: [['fill_plates', 9, 4, .53], ['fill_plates', 0, 2, .53], ['fill_plates_few', 9, 6, .52, 0, 1, 0, -.12], ['fill_potato', 0, 5, .565], ['fill_drum', 0, 6, .565], ['fill_potato', 1, 7, .555, 0, .55], ['fill_fries', 3, 4, .524], ['fill_chicken', 5, 4, .524], ['fill_fries', 2, 2, .40, 0, .5], ['fill_chicken', 5, 2, .40, 30, .5]],
    people: [{ who: 'egg', at: [2, 1], yaw: 0, sit: 1, order: 'fries' }, { who: 'mushroom', at: [4, 2], yaw: 90, sit: 1 }, { who: 'egg', at: [6, 2], yaw: -90, sit: 1, order: 'chicken' }, { who: 'mushroom', at: [7, 1.1], yaw: 10, walk: 1.0 }, { who: 'mushroom', at: [3.1, 3], yaw: 0 }, { who: 'egg', at: [3, 6], yaw: 0 }, { who: 'mushroom', at: [7.4, 6], yaw: 5 }, { who: 'egg', at: [5.3, 5.2], yaw: 180, walk: .8 }, { who: 'mushroom', at: [1.5, 4.9], yaw: -70, walk: 2.4 }],
  },
};
