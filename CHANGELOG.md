# 更新紀錄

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
