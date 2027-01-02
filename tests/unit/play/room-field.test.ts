import { expect, test } from 'vitest';
import { roomField } from '../../../src/client/play/model/room-field.ts';
import { normalizeRoomCode } from '../../../src/shared/codes.ts';

test('最多四個字，多打的不收；空白和連字號不算', () => {
  for (const raw of ['K7M4', 'k7m4', 'K7M4X', 'K7-M4', ' k7 m4 ', 'K7－M4', 'K7　M4', '- k 7 m 4 -'])
    expect(roomField(raw), raw).toBe('K7M4');
  expect(roomField('')).toBe('');
  expect(roomField('k7')).toBe('K7');
});

test('貼上邀請網址取裡面的房號，前面有字、後面有參數都可以', () => {
  for (const raw of [
    'https://example.com/r/K7M4',
    'http://localhost:5173/r/k7m4/',
    '來玩 https://example.com/r/K7M4?x=1#seat',
    'ABCDhttps://example.com/r/K7M4',
  ])
    expect(roomField(raw), raw).toBe('K7M4');
});

test('房號不對的網址、別的網址都不會湊出一間房', () => {
  for (const raw of ['https://example.com/', 'https://example.com/r/K7M4X', 'https://example.com/r/K0M4'])
    expect(roomField(raw), raw).toBe('');
});

test('打不出來的字照樣看得到，但不是合法的房號', () => {
  expect(roomField('AB0C')).toBe('AB0C');
  expect(normalizeRoomCode(roomField('AB0C'))).toBeNull();
});
