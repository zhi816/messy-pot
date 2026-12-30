import { describe, expect, it } from 'vitest';
import { LEVELS, levelById } from '../../src/shared/levels/index.ts';
import { plateCount } from '../helpers/count.ts';
import { evaluateLevel, playHuman } from '../helpers/human.ts';
import { play } from '../helpers/play.ts';

describe('真人模擬器（W8）', () => {
  it('同一個種子重跑得到完全相同的分數、星數與失誤統計', () => {
    const level = levelById('1-4')!;
    const a = playHuman(level, 2, { profile: 'casual', seed: 42 });
    const b = playHuman(level, 2, { profile: 'casual', seed: 42 });
    expect(b.summary).toEqual(a.summary);
    expect(b.stats).toEqual(a.stats);
  });

  it('新手團在會著火的關卡（1-5、2-4、3-4）：容器不洩漏且分數帳目正確', () => {
    for (const id of ['1-5', '2-4', '3-4']) {
      const level = levelById(id)!;
      const res = playHuman(level, 3, {
        profile: 'novice',
        seed: 7,
        inspect: (g) => {
          const n = plateCount(g);
          if (n !== g.plan.plates) {
            throw new Error(`${id} tick ${g.tick}：容器從 ${g.plan.plates} 變成 ${n}`);
          }
        },
      });
      expect(res.game.over).toBe(true);
      const { dishes, tips, left, burnt, late } = res.summary.lines;
      expect(dishes + tips - left - burnt - late).toBe(res.summary.score);
    }
  });

  it('四種人類失誤（猶豫、拿錯、忘記鍋子、撞工）都會真實觸發', () => {
    const l12 = levelById('1-2')!;
    const l15 = levelById('1-5')!;

    // 猶豫且分數低於完美機器人
    const bot = play(l12, 2);
    const casual = playHuman(l12, 2, { profile: 'casual', seed: 11 });
    expect(casual.stats.hesitations).toBeGreaterThan(0);
    expect(casual.summary.score).toBeLessThan(bot.summary.score);

    // 拿錯與撞工（新 1-2 只有 2 箱食材箱，改測 3 箱＋冷藏＋飲料機的新 1-3）
    const novice13 = playHuman(levelById('1-3')!, 3, { profile: 'novice', seed: 13 });
    expect(novice13.stats.wrongItems).toBeGreaterThan(0);
    expect(novice13.stats.overlaps).toBeGreaterThan(0);

    // 忘記鍋子且真的造成燒焦扣分
    const eval15 = evaluateLevel(l15, 2, 'novice', [1, 2, 3, 4, 5, 6]);
    expect(eval15.avgStats.forgottenPots).toBeGreaterThan(0);
    expect(eval15.avgBurns).toBeGreaterThan(0);
  });

  it('18 關 × 2 人：三種程度平均分數與星數遞增，且一般團不會幾乎全三星', () => {
    let noviceScore = 0;
    let casualScore = 0;
    let skilledScore = 0;
    let noviceStars = 0;
    let casualStars = 0;
    let skilledStars = 0;
    let casualThreeStars = 0;

    for (const [i, level] of LEVELS.entries()) {
      const seed = 100 + i;
      const n = playHuman(level, 2, { profile: 'novice', seed });
      const c = playHuman(level, 2, { profile: 'casual', seed });
      const s = playHuman(level, 2, { profile: 'skilled', seed });
      noviceScore += n.summary.score;
      casualScore += c.summary.score;
      skilledScore += s.summary.score;
      noviceStars += n.summary.stars;
      casualStars += c.summary.stars;
      skilledStars += s.summary.stars;
      if (c.summary.stars === 3) casualThreeStars++;
    }

    expect(noviceScore).toBeLessThan(casualScore);
    expect(casualScore).toBeLessThan(skilledScore);
    expect(noviceStars).toBeLessThan(casualStars);
    expect(casualStars).toBeLessThan(skilledStars);
    expect(casualThreeStars).toBeLessThan(LEVELS.length * 0.8);
  }, 20_000);

  it('全部 18 關 × 1–4 人（72 組）皆能正常結束且帳目正確', () => {
    for (const level of LEVELS) {
      for (const crew of [1, 2, 3, 4]) {
        const res = playHuman(level, crew, { profile: 'casual', seed: crew * 31 });
        expect(res.game.over, `${level.id} ${crew}P`).toBe(true);
        expect(res.summary.served, `${level.id} ${crew}P`).toBeGreaterThan(0);
        const { dishes, tips, left, burnt, late } = res.summary.lines;
        expect(dishes + tips - left - burnt - late, `${level.id} ${crew}P`).toBe(res.summary.score);
      }
    }
  }, 30_000);
});
