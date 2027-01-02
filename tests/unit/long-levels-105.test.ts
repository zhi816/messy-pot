import { describe, expect, it } from 'vitest';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { marksFor, planLevel } from '../../src/shared/sim/orders.ts';

// 問題 105：困難的關卡做長一點。多出來的時間要有新的人潮，星線不能比 4 分鐘的時候低
/** 加長前 1～4 人的三條星線 */
const BEFORE: Record<string, number[][]> = {
  '1-5': [
    [30, 165, 260],
    [105, 340, 595],
    [260, 580, 775],
    [380, 720, 950],
  ],
  '1-6': [
    [15, 120, 400],
    [110, 280, 650],
    [190, 395, 665],
    [245, 550, 970],
  ],
  '2-5': [
    [90, 260, 400],
    [245, 545, 795],
    [320, 705, 925],
    [635, 995, 1275],
  ],
  '2-6': [
    [80, 145, 210],
    [140, 330, 570],
    [210, 450, 915],
    [310, 640, 1175],
  ],
  '3-5': [
    [25, 115, 280],
    [155, 275, 590],
    [270, 475, 815],
    [335, 655, 1010],
  ],
  '3-6': [
    [30, 90, 220],
    [80, 150, 365],
    [165, 270, 550],
    [270, 425, 820],
  ],
  '4-5': [
    [75, 145, 225],
    [115, 230, 350],
    [195, 365, 585],
    [255, 495, 760],
  ],
  '4-6': [
    [30, 90, 185],
    [115, 220, 340],
    [175, 345, 575],
    [255, 430, 765],
  ],
  '5-5': [
    [70, 135, 215],
    [145, 280, 450],
    [230, 445, 720],
    [310, 595, 965],
  ],
  '5-6': [
    [85, 170, 275],
    [135, 255, 415],
    [205, 395, 635],
    [270, 520, 840],
  ],
};

describe('第 5 關 5 分鐘、第 6 關 5 分半（問題 105）', () => {
  it('每家店第 5 關 300 秒、第 6 關 330 秒，第 6 關過一半換菜單', () => {
    const long = LEVELS.filter((l) => l.index >= 5);
    expect(long.map((l) => l.id).sort()).toEqual(Object.keys(BEFORE));
    for (const level of long) {
      expect(level.seconds, level.id).toBe(level.index === 5 ? 300 : 330);
      if (level.change) expect(level.change.atSec, level.id).toBe(level.seconds / 2);
    }
  });

  it('多出來的時間有人潮或團客，不是只拖長；事件都排在這一局裡', () => {
    for (const id of Object.keys(BEFORE)) {
      const level = levelById(id)!;
      const events = [
        ...(level.rush ?? []).map((r) => r.toSec),
        ...(level.party ?? []).map((p) => p.atSec),
        ...(level.bell?.atSec ?? []),
      ];
      for (const sec of events) expect(sec, id).toBeLessThan(level.seconds);
      expect(Math.max(...events), id).toBeGreaterThanOrEqual(240);
    }
  });

  it('1～4 人的三條星線都不低於加長前', () => {
    for (const [id, before] of Object.entries(BEFORE)) {
      const level = levelById(id)!;
      for (const [i, old] of before.entries()) {
        const crew = i + 1;
        const marks = marksFor(level, crew, planLevel(level, crew).max);
        for (const [k, line] of old.entries())
          expect(marks[k], `${id} ${crew} 人 ${k + 1}★`).toBeGreaterThanOrEqual(line);
        expect(marks[0], id).toBeLessThan(marks[1]);
        expect(marks[1], id).toBeLessThan(marks[2]);
      }
    }
  });
});
