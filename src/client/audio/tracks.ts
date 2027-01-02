import alley from '../../../assets/music/alley-diner.m4a?url';
import alleyRush from '../../../assets/music/alley-diner-rush.m4a?url';
import bay from '../../../assets/music/bay-buffet.m4a?url';
import bayRush from '../../../assets/music/bay-buffet-rush.m4a?url';
import breakfast from '../../../assets/music/breakfast-shop.m4a?url';
import breakfastRush from '../../../assets/music/breakfast-shop-rush.m4a?url';
import pizza from '../../../assets/music/corner-pizza.m4a?url';
import pizzaRush from '../../../assets/music/corner-pizza-rush.m4a?url';
import granny from '../../../assets/music/granny-buffet.m4a?url';
import grannyRush from '../../../assets/music/granny-buffet-rush.m4a?url';
import lobby from '../../../assets/music/lobby.m4a?url';
import type { VenueId } from '../../shared/levels/types.ts';

export interface Track {
  url: string;
  /** 一圈幾秒，由 tools/music/encode.py 印出來 */
  loop: number;
  bpm: number;
}

export interface TrackSet {
  main: Track;
  /** 最後 30 秒的快版 */
  rush?: Track;
}

/** 檔名就是場地代號，快版加 -rush。換一首只要換檔案，再改這裡的秒數和速度 */
export const TRACKS: Record<VenueId | 'lobby', TrackSet> = {
  lobby: { main: { url: lobby, loop: 68.571429, bpm: 112 } },
  'corner-pizza': {
    main: { url: pizza, loop: 56.47059, bpm: 136 },
    rush: { url: pizzaRush, loop: 22.857143, bpm: 168 },
  },
  'bay-buffet': {
    main: { url: bay, loop: 54.339615, bpm: 106 },
    rush: { url: bayRush, loop: 28.656712, bpm: 134 },
  },
  'alley-diner': {
    main: { url: alley, loop: 61.276599, bpm: 94 },
    rush: { url: alleyRush, loop: 31.47542, bpm: 122 },
  },
  'breakfast-shop': {
    main: { url: breakfast, loop: 46.45161, bpm: 124 },
    rush: { url: breakfastRush, loop: 25.6, bpm: 150 },
  },
  'granny-buffet': {
    main: { url: granny, loop: 57.6, bpm: 100 },
    rush: { url: grannyRush, loop: 29.090907, bpm: 132 },
  },
};
