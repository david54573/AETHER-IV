# 更新紀錄

## v2.0.0 Beta

### 空間站導覽與貨運紀錄

- 飛行或戰鬥時，遊戲回報可辨識的太空站名稱後，右側自動切換為站點資訊。離站後恢復伺服器狀態，人員模式持續顯示伺服器狀態。
- 加入繁體中文地名與派羅外部貨櫃提示。導覽依地名觸發，圖示只供搜尋參考，無即時距離、精確方位或設施可用狀態。部分站名採暫譯。
- 最近到訪保留六筆及本機時間。飛近外部貨梯無須落地即可記錄，遊戲確認降落後同一筆加上綠框。排除單獨出現的派羅星系、端點星等區域名稱。
- 「屏蔽」立即移除同名紀錄並停止記錄該地點。「清空」只清除到訪列表。解除屏蔽請開啟電腦「連線設定」中的「地點屏蔽清單」，或平板「最近到訪」旁的「設定」。

### 生理監測與登船語音

- 心跳從 120 到 160 BPM、血氧從 50% 到 0%、生命值及飽食度和水分從 60% 到 0% 由橘漸變為紅。語音門檻仍可獨立設定。
- 從人員切換到飛行或戰鬥時，船體完整度、氫燃料及量子燃料低於 80% 的項目各播報一次。飛行和戰鬥互切不重播。

### 升級與隱私

關閉舊版，下載 win64 ZIP，完整解壓到新的可寫入資料夾。執行 AETHER.exe 後重新整理平板並配對。如只使用電腦，請執行 DesktopOnly.cmd。

若要沿用設定，在啟動前從舊資料夾複製 vitals.json（語音門檻）、daily.json（當日收支）及 stops.json（2.0 測試版的到訪紀錄與屏蔽清單，如有）。請勿公開分享這些檔案。平板僅限可信任的私人網路。

### English

Flight and combat now show station information when telemetry identifies a supported location. Diagrams are approximate. The six most recent visits show local times and green outlines for landings. Block or unblock locations on desktop and tablet. Clearing visits keeps the blocklist.

Vitals now use orange-to-red gradients. On boarding, separate Mandarin announcements report hull integrity, hydrogen and quantum fuel below 80%. Extract the win64 ZIP into a new folder, run AETHER.exe and pair your tablet again. Keep local JSON files private.

## v1.9.0 Beta

- **飛行與戰鬥位置**　電腦和平板都在船名下方顯示目前位置。長地名優先保留末端地點，遊戲未回報時顯示「位置未知」。
- **後燃器語音**　這輪能量曾低於 80%，回到 100% 時才播報「後燃器就緒」。最低值恰好 80% 時保持安靜。過熱、關閉和恢復可用提醒維持原設定。
- **NAV 警報**　躍遷模式保留推進器異常的畫面提示，靜音該項語音。回到 SCM 後恢復正常警報。
- **介面**　保留原本的戰鬥圓環與 11 個控制鍵，無需載入外部模型。

### 更新方式

關閉舊版，下載含 win64 的 ZIP 並完整解壓至新資料夾。若要沿用警報設定及當日收支紀錄，可自行將舊版的 vitals.json 和 daily.json 複製到新 EXE 旁。啟動 AETHER.exe 後重新整理平板並重新配對。

### English

Flight and combat now show your location on desktop and tablet. Boost readiness is announced at full charge only after falling below 80%. NAV silences thruster fault audio while keeping visual warnings. The dashboard retains its original tactical dial.

Extract the win64 ZIP into a new folder, run AETHER.exe and pair your tablet again. This is a free, independent Star Citizen integration, neither endorsed nor supported by RSI or Cloud Imperium Games.

## v1.8.0 Beta

- 平板加入飛行、戰鬥、人員動態儀表與伺服器曲線。
- 同步任務、收益、能源狀態與 G 力，保留 11 個飛船操作鍵。
- 限制語音排隊與平板配對紀錄數量，減少重複更新。
