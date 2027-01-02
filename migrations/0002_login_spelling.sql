-- login 用來比對（小寫），shown 是玩家當初打的寫法，畫面上顯示這個
ALTER TABLE logins ADD COLUMN shown TEXT NOT NULL DEFAULT '';
UPDATE logins SET shown = login;
