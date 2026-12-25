// What stands in the shops when they are open. Cells are taken from the level maps and never moved here.
// machines: [kit piece, col, row, yaw, whole piece?]   tables: [dining piece, col, row, yaw]   food: [piece, col, row, height, yaw, scale, dx, dz]
const BOARD = { wood: '#c99c6c', woodDark: '#8d6a4c', board: '#f0e2c8', knife: '#e7edf1', metal: '#d7dde0', metalDark: '#a9b4ba', water: '#a9cfd8', knob: '#d2ac62', plate: '#fbf7ee' };
export const SCENES = {
  '4-1': {
    size: .9,                                                                // how big the people are; the furniture stays as it is
    kit: { ...BOARD, cab: '#a3b39c', cabDoor: '#afbea8', top: '#99704f', baseDark: '#5f5147', bin: '#a3b39c', binLid: '#8b9c86' },
    machines: [['bin', 0, 4, 0, 1], ['crate', 0, 5, 90], ['crate', 0, 7, 90], ['crate', 1, 8, 180], ['board', 3, 8, 180], ['board', 5, 8, 180], ['sink', 12, 4, -90, 1], ['plate_rack', 12, 7, -90]],
    tables: [['table_booth', 3, 2], ['seat_booth', 2, 2, 90], ['seat_booth', 4, 2, -90], ['table_square', 6, 2], ['seat_square', 6, 3, 180], ['table_square', 9, 2], ['seat_square', 8, 2, 90], ['seat_square', 10, 2, -90]],
    food: [['ware_plates_4', 12, 7, .53], ['ware_plates_2', 12, 5, .52], ['fill_dough', 0, 5, .565], ['fill_tomato', 0, 7, .565], ['fill_cheese', 1, 8, .565], ['item_tomato_cut', 3, 8, .555], ['fill_pizza_raw', 5, 8, .55], ['fill_pizza', 7, 8, .525], ['fill_pizza_raw', 8, 8, .525], ['fill_pizza', 6, 4, .52], ['fill_pizza', 3, 2, .40], ['fill_pizza', 9, 2, .40]],
    people: [{ who: 'bean:pea', at: [2, 2], yaw: 90, sit: 1, order: ['pizza'] }, { who: 'bean:butter', at: [4, 2], yaw: -90, sit: 1 }, { who: 'bean:sky', at: [6, 3], yaw: 180, sit: 1, order: ['pizza'] }, { who: 'bean:taro', at: [10, 2], yaw: -90, sit: 1, order: ['pizza'] }, { who: 'bean:cream', at: [7.1, 1.1], yaw: 60, walk: 1.2 }, { who: 'bean:mint', at: [11, 3.1], yaw: 190, walk: 2.2 }, { who: 'mushroom', at: [5, 4.1], yaw: 180, walk: .9 }, { who: 'tomato', at: [1.3, 6.0], yaw: -80 }, { who: 'sprout', at: [5, 7], yaw: 0 }, { who: 'icecream', at: [8.4, 5.9], yaw: 80, walk: 2.2 }],
  },
  '4-2': {
    size: .9,
    kit: { ...BOARD, cab: '#e8d9b8', cabDoor: '#f1e5c8', top: '#8f6148', baseDark: '#5d4a3e', bin: '#b5594a', binLid: '#98493c' },
    machines: [['bin', 0, 1, 90, 1], ['crate', 7, 8, 180], ['crate', 8, 8, 180], ['crate', 9, 8, 180], ['board', 10, 8, 180], ['board', 12, 7, -90], ['sink', 5, 8, 180, 1], ['plate_rack', 11, 4, 0], ['plate_rack', 11, 8, 180]],
    tables: [['table_square', 9, 2], ['seat_square', 8, 2, 90], ['seat_square', 10, 2, -90], ['table_square', 6, 3], ['seat_square', 6, 2, 0], ['seat_square', 6, 4, 180], ['table_booth', 3, 5], ['seat_booth', 2, 5, 90], ['seat_booth', 4, 5, -90]],
    food: [['ware_plates_4', 11, 4, .53], ['ware_plates_4', 11, 8, .53], ['ware_plates_2', 6, 8, .52], ['fill_dough', 7, 8, .565], ['fill_tomato', 8, 8, .565], ['fill_cheese', 9, 8, .565], ['item_tomato_cut', 10, 8, .555], ['fill_pizza_raw', 12, 7, .55], ['fill_pizza', 12, 5, .525, 90], ['fill_pizza_raw', 12, 6, .525, 90], ['fill_pizza', 8, 5, .52], ['fill_cola', 4, 3, .52], ['fill_pizza', 9, 2, .40], ['fill_pizza', 6, 3, .40, 0, .9, -.10, .08], ['fill_cola', 6, 3, .40, 0, 1, .14, -.05], ['ware_plates_dirty', 3, 5, .40]],
    people: [{ who: 'bean:butter', at: [8, 2], yaw: 90, sit: 1, order: ['pizza'] }, { who: 'bean:sky', at: [10, 2], yaw: -90, sit: 1 }, { who: 'bean:taro', at: [6, 2], yaw: 0, sit: 1, order: ['pizza', 'cola'] }, { who: 'bean:pea', at: [2, 5], yaw: 90, sit: 1, order: ['pizza'] }, { who: 'bean:cream', at: [7.4, 1.1], yaw: 60, walk: 1.2 }, { who: 'bean:mint', at: [3.6, 6.9], yaw: -60, walk: 2.2 }, { who: 'egg', at: [2.1, 1.5], yaw: 170, walk: .9 }, { who: 'mushroom', at: [10.7, 5.7], yaw: 80 }, { who: 'sprout', at: [8.4, 7], yaw: 0 }, { who: 'icecream', at: [5.4, 6.4], yaw: 40, walk: 2.2 }],
  },
  '4-3': {
    size: .9,
    kit: { ...BOARD, cab: '#a9c3b6', cabDoor: '#b7cfc3', top: '#cda679', baseDark: '#6a5d50', bin: '#a9c3b6', binLid: '#86a295' },
    machines: [['crate', 1, 0, 0], ['crate', 3, 0, 0], ['bin', 4, 0, 0, 1], ['crate', 5, 0, 0], ['board', 0, 1, 90], ['board', 0, 2, 90], ['sink', 5, 4, -90, 1], ['plate_rack', 3, 7, 180]],
    tables: [['table_bar', 11, 3, 90], ['seat_stool', 10, 1, 90], ['seat_stool', 10, 4, 90], ['table_square', 7, 3], ['seat_square', 7, 2, 0], ['seat_square', 7, 4, 180], ['table_square', 7, 6], ['seat_square', 8, 6, -90]],
    food: [['ware_plates_4', 3, 7, .53], ['ware_plates_2', 5, 5, .52], ['fill_dough', 1, 0, .565], ['fill_tomato', 3, 0, .565], ['fill_cheese', 5, 0, .565], ['item_tomato_cut', 0, 1, .555], ['fill_pizza_raw', 0, 2, .55], ['fill_pizza', 0, 3, .525, 90], ['fill_pizza_raw', 0, 4, .525, 90], ['fill_salad', 5, 3, .52], ['fill_pizza', 5, 6, .52], ['fill_salad', 11, 1, .40], ['fill_pizza', 7, 3, .40], ['fill_cola', 11, 4, .40, 0, 1, -.08, .1], ['ware_plates_dirty', 7, 6, .40]],
    people: [{ who: 'bean:sky', at: [10, 1], yaw: 90, sit: 1, order: ['salad'] }, { who: 'bean:pea', at: [10, 4], yaw: 90, sit: 1, order: ['salad', 'cola'] }, { who: 'bean:cream', at: [7, 2], yaw: 0, sit: 1, order: ['pizza'] }, { who: 'bean:butter', at: [8, 6], yaw: -90, sit: 1, order: ['pizza'] }, { who: 'bean:taro', at: [11.4, 7.0], yaw: -80, walk: 1.2 }, { who: 'bean:mint', at: [8.6, 4.4], yaw: 30, walk: 2.2 }, { who: 'egg', at: [1.4, 2.6], yaw: -80 }, { who: 'mushroom', at: [3.4, 5.7], yaw: 10, walk: 2.2 }, { who: 'tomato', at: [4.2, 2.0], yaw: 160, walk: .9 }, { who: 'sprout', at: [6.15, 4.7], yaw: -90 }],
  },
  '5-1': {
    size: .9,
    kit: { ...BOARD, cab: '#81a3b4', cabDoor: '#8fb0c0', top: '#bd9f7b', baseDark: '#5b6468', bin: '#8fb0c0', binLid: '#6d8fa1', stove: '#8fb0c0', stoveTop: '#d9dcd9' },
    machines: [['board', 1, 0, 0], ['board', 3, 0, 0], ['crate', 0, 1, 90], ['crate', 0, 3, 90], ['bin', 0, 5, 90, 1], ['stove_fry', 4, 7, 180, 1], ['stove_fry', 5, 7, 180, 1], ['sink', 7, 7, 180, 1], ['plate_rack', 5, 5, 90], ['plate_rack', 12, 3, -90]],
    tables: [['table_cafe', 8, 2], ['seat_cafe', 7, 2, 90], ['seat_cafe', 9, 2, -90], ['table_cafe', 7, 5], ['seat_cafe', 7, 4, 0], ['table_cafe', 9, 5], ['seat_cafe', 9, 4, 0], ['seat_cafe', 9, 6, 180]],
    food: [['ware_plates_4', 5, 5, .53], ['ware_plates_4', 12, 3, .53], ['ware_plates_2', 6, 7, .52], ['fill_potato', 0, 1, .565], ['fill_drum', 0, 3, .565], ['fill_potato', 1, 0, .555, 0, .55], ['fill_fries', 5, 3, .524, 90], ['fill_chicken', 5, 4, .524, 90], ['fill_fries', 8, 2, .40, 0, .5], ['fill_chicken', 7, 5, .40, 30, .5], ['ware_plates_dirty', 9, 5, .40]],
    people: [{ who: 'bean:mint', at: [7, 2], yaw: 90, sit: 1, order: ['fries'] }, { who: 'bean:butter', at: [9, 2], yaw: -90, sit: 1 }, { who: 'bean:taro', at: [7, 4], yaw: 0, sit: 1, order: ['chicken'] }, { who: 'bean:pea', at: [9, 6], yaw: 180, sit: 1, order: ['chicken', 'fries'] }, { who: 'bean:cream', at: [10.6, 1.3], yaw: 60, walk: 1.2 }, { who: 'bean:sky', at: [10.8, 5.1], yaw: 10, walk: 2.2 }, { who: 'mushroom', at: [3, 6], yaw: 0 }, { who: 'egg', at: [1.4, 2.4], yaw: -90 }, { who: 'tomato', at: [5.6, 6], yaw: 70, walk: 2.4 }, { who: 'icecream', at: [3.6, 2.6], yaw: 60, walk: .8 }],
  },
  '5-2': {
    size: .9,
    kit: { ...BOARD, cab: '#a8bd97', cabDoor: '#b6c9a5', top: '#d3b48a', baseDark: '#5a5f52', bin: '#a8bd97', binLid: '#86a077', stove: '#b6c9a5', stoveTop: '#e9e8dd' },
    machines: [['plate_rack', 6, 0, 0], ['crate', 7, 0, 0], ['crate', 9, 0, 0], ['crate', 10, 1, 0], ['board', 11, 2, -90], ['stove_fry', 12, 3, -90, 1], ['stove_fry', 12, 4, -90, 1], ['sink', 7, 6, 90, 1], ['bin', 9, 7, 180, 1]],
    tables: [['table_cafe', 2, 2], ['seat_cafe', 1, 2, 90], ['seat_cafe', 3, 2, -90], ['table_cafe', 5, 4], ['seat_cafe', 5, 3, 0], ['seat_cafe', 5, 5, 180], ['table_cafe', 2, 4], ['seat_cafe', 3, 4, -90], ['seat_cafe', 2, 5, 180]],
    food: [['ware_plates_4', 6, 0, .53], ['ware_plates_2', 8, 7, .52], ['fill_drum', 7, 0, .565], ['fill_potato', 9, 0, .565], ['fill_shrimp', 10, 1, .565], ['fill_potato', 11, 2, .555, 0, .55], ['fill_fries', 7, 3, .524], ['fill_chicken', 7, 4, .524], ['fill_shrimp_fried', 7, 5, .524], ['fill_fries', 2, 2, .40, 0, .5], ['fill_cola', 2, 2, .40, 0, 1, .16, .12], ['fill_chicken', 5, 4, .40, 30, .5], ['ware_plates_dirty', 2, 4, .40]],
    people: [{ who: 'bean:taro', at: [1, 2], yaw: 90, sit: 1, order: ['fries', 'cola'] }, { who: 'bean:cream', at: [3, 2], yaw: -90, sit: 1 }, { who: 'bean:sky', at: [5, 3], yaw: 0, sit: 1, order: ['shrimp'] }, { who: 'bean:butter', at: [3, 4], yaw: -90, sit: 1, order: ['chicken', 'fries'] }, { who: 'bean:mint', at: [5.4, 1.2], yaw: 60, walk: 1.2 }, { who: 'bean:pea', at: [3.6, 6.1], yaw: -90, walk: 2.2 }, { who: 'egg', at: [10.7, 4.4], yaw: 80, walk: .9 }, { who: 'mushroom', at: [9.2, 1.4], yaw: 170 }, { who: 'tomato', at: [9.6, 6.2], yaw: 10, walk: 2.2 }, { who: 'sprout', at: [6.2, 6.1], yaw: 70, walk: .8 }],
  },
};
