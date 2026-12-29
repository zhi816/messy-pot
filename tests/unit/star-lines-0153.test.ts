import { describe, expect, it } from 'vitest';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { isSoon } from '../../src/shared/levels/release.ts';

/**
 * 0.1.5.3 Step 6 星線守門（宇核准，2026-12-28）。
 * 1-1～1-6、2-1～2-6 × 1～4 人共 48 列照 Step 5 表格
 * （docs/design/sim/0153-star-table-1x-2x.md；2-1 1P 三星定案 155，
 * 1-6 加密後新線）。星線來源是關卡檔 starTune 比例，
 * levels.py write 重新產生 generated，遊戲讀 generated。
 * 同版解鎖 1/2 主題共 24 關，阿嬤 3-x 繼續鎖。
 */
const STARS: Record<string, Record<string, number[]>> = {
  '1-1': { '1': [40, 80, 130], '2': [90, 180, 290], '3': [115, 220, 355], '4': [140, 270, 440] },
  '1-2': { '1': [50, 100, 160], '2': [120, 230, 370], '3': [180, 345, 555], '4': [235, 455, 740] },
  '1-3': { '1': [50, 95, 155], '2': [120, 230, 375], '3': [160, 310, 495], '4': [220, 430, 695] },
  // 1-4 新 8 桌 22 位帶位地圖星線：依 origin/claude/multi-ai-handoff docs/levels/drafts/redesign/1-4.json
  '1-4': { '1': [125, 195, 330], '2': [225, 380, 585], '3': [385, 595, 825], '4': [580, 820, 1020] },
  '1-5': { '1': [40, 80, 125], '2': [100, 190, 310], '3': [155, 305, 490], '4': [210, 405, 650] },
  '1-6': { '1': [40, 80, 130], '2': [80, 155, 255], '3': [130, 250, 400], '4': [180, 345, 555] },
  '2-1': { '1': [45, 90, 155], '2': [90, 175, 280], '3': [125, 240, 385], '4': [150, 290, 465] },
  '2-2': { '1': [65, 130, 210], '2': [145, 280, 455], '3': [210, 400, 650], '4': [270, 520, 840] },
  '2-3': { '1': [80, 160, 255], '2': [175, 340, 550], '3': [275, 530, 855], '4': [345, 670, 1085] },
  '2-4': { '1': [70, 135, 215], '2': [185, 355, 575], '3': [245, 470, 760], '4': [305, 585, 945] },
  '2-5': { '1': [65, 120, 195], '2': [155, 300, 480], '3': [230, 445, 720], '4': [310, 600, 970] },
  '2-6': { '1': [55, 105, 170], '2': [135, 260, 420], '3': [205, 400, 640], '4': [295, 575, 930] },
};

describe('0.1.5.3：巷口小館＋早安早餐店星線與解鎖', () => {
  it('1-1～1-6、2-1～2-6 × 1～4 人 48 列星線照核准表格', () => {
    let rows = 0;
    for (const [id, byCrew] of Object.entries(STARS)) {
      const level = levelById(id);
      expect(level, id).toBeTruthy();
      for (const [crew, stars] of Object.entries(byCrew)) {
        rows += 1;
        expect(level?.stars?.[crew], `${id} ${crew}人`).toEqual(stars);
      }
    }
    expect(rows).toBe(48);
  });

  it('開放 24 關（1/2/4/5 主題），阿嬤 3-1～3-6 繼續鎖', () => {
    const open = LEVELS.filter((l) => !isSoon(l.id)).map((l) => l.id);
    expect(open).toHaveLength(24);
    for (const id of Object.keys(STARS)) expect(open, id).toContain(id);
    for (const id of ['3-1', '3-2', '3-3', '3-4', '3-5', '3-6']) expect(isSoon(id), id).toBe(true);
  });
});
