# AETHER IV

**Star Citizen 雙螢幕儀表板 · Windows x64 · 繁體中文 · v2.0.0 Beta**

[下載免安裝版](https://github.com/david54573/AETHER-IV/releases/tag/v2.0.0) · [完整操作說明](Guide.txt) · [更新說明](CHANGELOG.md) · [English](#english)

把飛行與角色資訊放到副螢幕，或用同一個私人網路內的平板查看狀態、操作飛船。

**2.0 新功能**　飛行和戰鬥時自動顯示站點資訊。最近六筆到訪可清空、屏蔽或解除屏蔽。新增生理數值漸變與登船語音檢查。

| 畫面 | 主要資訊 |
| --- | --- |
| 飛行 | 速度、護盾、起落架、G 力、後燃器、九項能源狀態 |
| 戰鬥 | 七段式速度與船體健康度、可發射武器、熱誘彈與干擾彈 |
| 人員 | 生命值、血氧、飽食度、水分、心率與環境 |
| 共用 | 追蹤任務、今日淨收益、最近到訪、伺服器狀態或站點示意圖 |

## 開始使用

1. 從 Releases 下載檔名含 win64 的 ZIP，完整解壓後執行 AETHER.exe。只用電腦時可執行 DesktopOnly.cmd。
2. 在遊戲設定開啟 Game Telemetry，保留 Local Only。將遊戲提供的通行碼輸入電腦端「連線設定」。
3. 需要飛船控制或效能資料時，分別開啟 Game Telemetry Actions 或 Game Telemetry Debug Info。
4. 平板使用同一個可信任的私人網路，輸入電腦畫面上方的網址與八位配對碼。建議橫向使用。

實際可用資料及操作依遊戲版本、船型與座位而異。控制鍵會直接送出遊戲操作。心率波形與人體為示意動畫。

## 隱私與支援

平板使用未加密的區域網路 HTTP，請勿對外開放 8080 埠。遊戲通行碼只在記憶體中使用。daily.json 保存日期、角色名稱雜湊與當日初始餘額，vitals.json 保存警報門檻，stops.json 保存到訪紀錄和屏蔽清單。請勿上傳這些檔案、配對碼、通行碼或未遮蔽的截圖。

[支援與隱私問題](https://github.com/david54573/AETHER-IV/issues) 請只提供不含個資的問題摘要。

## English

Version 2.0 adds station guides, six recent visits, location blocking, vital sign gradients and boarding alerts. Keep stops.json private.

A free Windows x64 companion dashboard for Star Citizen with a Traditional Chinese interface, Mandarin alerts and an optional tablet HUD. It is an independent project, neither endorsed nor supported by RSI or Cloud Imperium Games.

Extract the entire win64 ZIP from Releases. Run AETHER.exe for desktop and tablet or DesktopOnly.cmd for desktop alone. Enable Game Telemetry with Local Only in the game. Enter the game passphrase on the PC. Pair a tablet using the displayed address and eight-digit code on a trusted private LAN only. HTTP is unencrypted. Never forward port 8080. Controls depend on the ship, seat and enabled actions. Local files store alert thresholds and daily starting balance with a hashed player name. Keep settings, credentials and pairing codes out of public issues.

## Run from source

Windows x64 with Python 3.13 and Tk. Run these commands from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe AETHER.pyw
```

追加 --desktop 可停用平板服務。打包與測試方式見 [BUILD.md](BUILD.md)。

## 第三方聲明

本工具免費、非官方，未獲 RSI 或 Cloud Imperium Games 背書或支援。僅供 Star Citizen 使用。sc/ 為 Star Citizen SDK 5.0.4 原始協定定義產生的 Python 綁定。AETHER 新增儀表、控制、平板服務與警報。SDK 授權及第三方聲明見 [Licenses](Licenses/)。本專案未另行授予自製部分的通用開源授權。
