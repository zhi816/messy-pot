// What stands in the levels with two screens when they are open. Same lists as in shop_scenes.js; cells are those of the whole map.
const BOARD = { wood: '#c99c6c', woodDark: '#8d6a4c', board: '#f0e2c8', knife: '#e7edf1', metal: '#d7dde0', metalDark: '#a9b4ba', water: '#a9cfd8', knob: '#d2ac62', plate: '#fbf7ee' };
export const SCENES = {
  '4-5': {
    size: .9,
    kit: { ...BOARD, cab: '#8f9d77', cabDoor: '#9dab86', top: '#a9764f', baseDark: '#5b4a3c', bin: '#8f9d77', binLid: '#6b7a55' },
    machines: [['bin', 0, 5, 0, 1], ['plate_rack', 0, 6, 90], ['plate_rack', 11, 6, -90], ['board', 3, 7, 0], ['sink', 7, 7, 0, 1], ['bin', 11, 10, 0, 1], ['crate', 0, 11, 90], ['crate', 0, 12, 90], ['crate', 11, 11, -90], ['board', 11, 12, -90],
      ['crate', 1, 14, 180], ['crate', 3, 14, 180], ['board', 4, 14, 180], ['crate', 5, 14, 180], ['board', 7, 14, 180], ['crate', 8, 14, 180], ['crate', 10, 14, 180]],
    tables: [['table_long', 3, 3], ['seat_square', 2, 2, 0], ['seat_square', 4, 2, 0], ['seat_square', 2, 4, 180], ['seat_square', 4, 4, 180], ['table_booth', 8, 3], ['seat_booth', 7, 3, 90], ['seat_booth', 9, 3, -90], ['table_booth', 6, 5], ['seat_booth', 5, 5, 90], ['seat_booth', 7, 5, -90]],
    food: [['ware_plates_4', 0, 6, .53], ['ware_plates_4', 11, 6, .53], ['ware_plates_2', 8, 7, .52], ['fill_dough', 0, 11, .565], ['fill_dough', 0, 12, .565], ['fill_dough', 1, 14, .565], ['fill_tomato', 3, 14, .565], ['item_tomato_cut', 4, 14, .555], ['fill_tomato', 5, 14, .565], ['fill_cheese', 8, 14, .565], ['fill_cheese', 10, 14, .565], ['fill_pizza_raw', 7, 14, .55],
      ['fill_pizza', 5, 7, .525], ['fill_pizza_raw', 6, 7, .525], ['fill_pizza', 2, 3, .40], ['fill_cola', 3, 3, .40, 0, 1, .05, -.1], ['fill_pizza', 4, 3, .40], ['fill_pizza', 8, 3, .40], ['ware_plates_dirty', 6, 5, .40]],
    people: [{ who: 'sprout', at: [2, 2], yaw: 0, sit: 1, order: ['pizza'] }, { who: 'tomato', at: [4, 2], yaw: 0, sit: 1, order: ['cola'] }, { who: 'egg', at: [2, 4], yaw: 180, sit: 1 }, { who: 'icecream', at: [4, 4], yaw: 180, sit: 1 }, { who: 'mushroom', at: [7, 3], yaw: 90, sit: 1 }, { who: 'tomato', at: [9, 3], yaw: -90, sit: 1, order: ['pizza', 'cola'] }, { who: 'egg', at: [5, 5], yaw: 90, sit: 1, order: ['pizza'] },
      { who: 'mushroom', at: [6.1, 1.05], yaw: 5, walk: 1.2 }, { who: 'egg', at: [9.4, 5.2], yaw: 70, walk: .9 }, { who: 'mushroom', at: [2.6, 6.0], yaw: 0 }, { who: 'sprout', at: [3.3, 8.1], yaw: 180 }, { who: 'tomato', at: [1.2, 9.4], yaw: -90 }, { who: 'icecream', at: [7.6, 10.6], yaw: 60, walk: 2.2 }, { who: 'mushroom', at: [4.0, 13], yaw: 0 }, { who: 'egg', at: [9.8, 12.2], yaw: 80, walk: 1.0 }],
  },
  '4-6': {
    size: .9,
    kit: { ...BOARD, cab: '#d9a94e', cabDoor: '#e4b95f', top: '#7a5744', baseDark: '#4d3d38', bin: '#8b5d66', binLid: '#694550' },
    machines: [['plate_rack', 0, 4, 90], ['plate_rack', 0, 5, 90], ['bin', 12, 6, 0, 1], ['board', 3, 7, 0], ['sink', 9, 7, 0, 1], ['sink', 12, 9, -90, 1], ['crate', 12, 11, -90], ['crate', 12, 12, -90], ['board', 4, 11, 90], ['board', 4, 12, 90], ['board', 8, 11, -90], ['board', 8, 13, -90],
      ['crate', 1, 14, 180], ['crate', 3, 14, 180], ['crate', 5, 14, 180], ['board', 6, 14, 180], ['crate', 7, 14, 180], ['crate', 9, 14, 180], ['bin', 11, 14, 180, 1]],
    tables: [['table_long5', 5, 3], ['seat_square', 4, 2, 0], ['seat_square', 6, 2, 0], ['seat_square', 4, 4, 180], ['seat_square', 6, 4, 180], ['seat_square', 2, 3, 90], ['seat_square', 8, 3, -90], ['table_booth', 10, 5], ['seat_booth', 9, 5, 90], ['seat_booth', 11, 5, -90]],
    food: [['ware_plates_4', 0, 4, .53], ['ware_plates_4', 0, 5, .53], ['ware_plates_2', 10, 7, .52], ['ware_plates_dirty', 12, 8, .52], ['fill_dough', 1, 14, .565], ['fill_dough', 3, 14, .565], ['fill_tomato', 5, 14, .565], ['item_tomato_cut', 6, 14, .555], ['fill_tomato', 7, 14, .565], ['fill_cheese', 9, 14, .565], ['fill_cheese', 12, 11, .565], ['fill_dough', 12, 12, .565], ['fill_pizza_raw', 4, 12, .55, 90], ['fill_pizza_raw', 8, 12, .525], ['item_tomato_cut', 8, 13, .555],
      ['fill_pizza', 5, 7, .525], ['fill_pizza_raw', 7, 7, .525], ['fill_pizza', 4, 3, .40], ['fill_cola', 5, 3, .40, 0, 1, .02, -.1], ['fill_pizza', 6, 3, .40], ['ware_plates_dirty', 7, 3, .40, 0, 1, .1], ['fill_pizza', 10, 5, .40]],
    people: [{ who: 'sprout', at: [4, 2], yaw: 0, sit: 1, order: ['pizza'] }, { who: 'tomato', at: [6, 2], yaw: 0, sit: 1, order: ['cola'] }, { who: 'egg', at: [4, 4], yaw: 180, sit: 1 }, { who: 'icecream', at: [6, 4], yaw: 180, sit: 1 }, { who: 'mushroom', at: [2, 3], yaw: 90, sit: 1, order: ['pizza', 'cola'] }, { who: 'tomato', at: [8, 3], yaw: -90, sit: 1 }, { who: 'egg', at: [11, 5], yaw: -90, sit: 1, order: ['pizza'] },
      { who: 'mushroom', at: [9.1, 1.1], yaw: 5, walk: 1.2 }, { who: 'egg', at: [2.4, 5.9], yaw: -60, walk: .9 }, { who: 'sprout', at: [5.2, 6.0], yaw: 0 }, { who: 'icecream', at: [6.4, 8.1], yaw: 180 }, { who: 'tomato', at: [1.2, 9.4], yaw: -90 }, { who: 'mushroom', at: [6.0, 11.0], yaw: 60, walk: 2.2 }, { who: 'egg', at: [6.0, 13], yaw: 0 }, { who: 'sprout', at: [10.4, 11.4], yaw: 80, walk: 1.0 }],
  },
};
