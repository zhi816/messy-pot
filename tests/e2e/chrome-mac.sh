#!/bin/sh
# macOS 上測試用的 Chrome 入口：對「這一次啟動」關掉 App Nap，不改系統設定，也不影響平常開的 Chrome。
# 不關的話，同時開幾個無視窗 Chrome 時偶爾整個卡住（主執行緒停在向系統申請 App Nap 斷言），
# newContext / newPage 永遠不回來。Playwright 的 args 只收 - 開頭的字，帶不了後面的 YES，所以用腳本補。
exec "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "$@" -NSAppSleepDisabled YES
