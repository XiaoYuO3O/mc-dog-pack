# mc-dog 硬核模組包（Forge 1.20.1）

給 2–5 位朋友一起玩的硬核生存模組包。伺服器由主機架設，朋友透過 **Tailscale** 私人網路連線（不對外開放通訊埠）。

> **🤖 朋友的 AI Agent 導覽三寶（裝完就能當隨身軍師）**：
> - [`WORLD_STATUS.md`](WORLD_STATUS.md)：**目前全隊世界進度快照**（去識別化；含目前階段、天數／季節、怪物難度、已解鎖資源與推薦下一步，每次同步自動更新）。
> - [`CHANGELOG.md`](CHANGELOG.md)：**版本更新日誌**（最新版的 30 秒速讀、新增模組、規則調整與修正紀錄）。
> - [`PLAYER_GUIDE.md`](PLAYER_GUIDE.md)：**完整玩法與規則手冊**（全部 52 個模組清單、客製化數值、5 階段 22 節點冒險路線、開局到後期遊玩情境、Epic Fight 全 39 技能速查表與 FAQ）。

- **版本**：模組包 **0.3.0**，Minecraft **1.20.1**＋Forge **47.4.29**，共 52 個模組（玩家端裝 49 個，連鎖挖礦、屍體飾品相容與 BaguetteLib 只裝在伺服器；全部來自 Modrinth，本倉庫不含任何 jar）
- **語言**：遊戲預設**繁體中文**（安裝時在你的電腦產生繁中資源包）
- **材質包**：[Ashen 16x](https://modrinth.com/resourcepack/ashen)（16x 中世紀奇幻風，安裝時自動下載並啟用；不喜歡可在「選項 → 資源包」把它移到左邊停用，不影響連線）
- **光影與動態光源**：[Complementary Shaders - Reimagined](https://modrinth.com/shader/complementary-reimagined)（搭配 Embeddium＋Oculus，安裝時自動下載並預設開啟；進遊戲按 **`K`** 可隨時一鍵開關光影，不影響連線），另內建 **RyoamicLights** 支援手持火把／發光物品動態照明（關光影時也有效）
- **生存守則**：溫度（Cold Sweat）＋**四季**（Serene Seasons，夏熱冬冷）＋口渴（Thirst Was Reclaimed，支援空手蹲下右鍵水源喝水，也可用陶碗／玻璃瓶煮沸淨化）；**不能徒手擼樹**（No Tree Punching，要先做燧石工具）
- **部位血量**（First Aid）：頭、身體、手、腳分開扣血；**不會自然回血**，只能靠**繃帶／藥品**、**睡覺**（回 25%）或**待在床或點燃的營火 3 格內休息**（脫離戰鬥 10 秒後，每 5 秒回半顆心）；藥水與金蘋果不回血
- **死亡懲罰與屍體保管**：倒地 120 秒內隊友靠近按住即可救起（Hardcore Revival）；死亡重生後虛弱 3 分鐘（Reliable Requiem）；**Corpse 屍體保管**（含 Curios 飾品欄相容），死亡會在原地留下屍體保存裝備不噴失（右鍵打開屍體可一鍵歸位裝備，按 **`U`** 可查死亡紀錄與座標；仍維持 `keepInventory=false`）
- **戰鬥與冒險**：Epic Fight 動作戰鬥（預設關閉頭頂血條以避開夜魅閃退，血量請用 Jade 看）、**Spartan Weaponry** 中世紀冷兵器（含 Epic Fight 動作相容）、**Immersive Armors**（10 套特色中世紀防具）、YUNG's Better Dungeons、When Dungeons Arise、The Aether、The Undergarden、Biomes O' Plenty、Alex's Caves、Improved Mobs
- **輔助**：**mc-dog 冒險指引**（按 **`L`** 開啟 5 階段進度樹，搭配 Better Advancements 放大介面，達成里程碑送少量保命補給）、**Enchanting Infuser**（附魔灌注台自選附魔詞條，普通台與進階台皆開放選取修補／靈魂疾走等寶藏附魔）、**Sophisticated Backpacks**（掛 Curios 背部欄擴充攜帶空間，僅禁用防火防爆升級）、**Carry On**（空手蹲下右鍵搬運箱子與生物，已封鎖石碑、屍體、溫控裝置與附魔灌注台）、JEI（合成表）、**JER**（純玩家端，擴充查詢掉落／礦層／寶箱）、Jade（準心指向方塊／容器／生物顯示詳細資訊）、AppleSkin（滑鼠移到食物／水瓶顯示飽食度與口渴回復量）、**Waystones**（傳送石碑，可跨遠距離或維度傳送）、Xaero 小地圖＋世界地圖（伺服器關閉怪物雷達與洞穴透視）、Nemo's Inventory Sorting＋**Mouse Tweaks**（整理與滑鼠快速分裝）、**Clumps＋FerriteCore**（經驗球合併與省記憶體）、連鎖挖礦（**蹲下**才觸發、一次最多 32 格、只限礦石與原木，且要用對的工具）

## 🤖 給 AI Agent：幫朋友裝好就能玩

照順序執行。**登入、接受分享連結這兩步必須由玩家本人操作**，Agent 只負責安裝與設定。

### 0. 前置條件（先確認）
- 已安裝**官方 Minecraft 啟動器**，並用**正版帳號登入過一次**（會產生 `.minecraft/launcher_profiles.json`）
- 有 `git` 與 **Python 3.11 以上**（含 `pip`；安裝時會用 `pip install --user opencc==1.4.2` 裝簡轉繁工具）
- **Java 17 以上**（只用來執行 Forge 安裝檔）：用啟動器玩過一次 1.20.1 以上版本就會自帶；沒有時腳本會停下（`[阻擋]`）並給安裝指令——Windows `winget install EclipseAdoptium.Temurin.17.JRE`、macOS `brew install --cask temurin@17`

### 1. 安裝 Tailscale
| 系統 | 指令 |
|---|---|
| Windows | `winget install --id Tailscale.Tailscale -e` |
| macOS | `brew install --cask tailscale`（或從 App Store 安裝 Tailscale） |

安裝後請**玩家本人**：
1. 開啟 Tailscale，用自己的帳號登入（Google / Microsoft / GitHub 皆可）。
2. 點開主機傳給你的**節點分享連結**並接受，你的 Tailscale 裡就會出現名為 `xiaoyu` 的機器。

### 2. 下載本倉庫並安裝用戶端
先**完全關閉 Minecraft 啟動器**，再執行：
```bash
git clone https://github.com/XiaoYuO3O/mc-dog-pack.git
cd mc-dog-pack
python client/install_client.py
```
腳本會：找 Java 17（優先用啟動器內建的）→ 從 Forge 官方網站安裝 Forge 47.4.29 → 從 Modrinth 下載 49 個模組並核對雜湊 → 產生繁中資源包 `mc-dog-zh_tw` 並把遊戲語言設成繁體中文 → 下載並啟用 Ashen 16x 材質包（排在繁中下面）→ 下載並預設啟用 Complementary Reimagined 光影包（遊戲內按 `K` 可開關）→ 啟用空手喝水並關閉 Epic Fight 頭頂血條（防夜魅 NPE 閃退）→ 在啟動器新增啟動檔「**mc-dog 硬核伺服器**」（使用獨立遊戲資料夾，不會動到其他模組包）→ 自動從 Tailscale 找到 `xiaoyu` 並加進多人遊戲清單。

找不到伺服器時，向主機要位址（`100.x.y.z`）後改用：
```bash
python client/install_client.py --server 100.x.y.z
```

### 3. 進入遊戲
打開 Minecraft 啟動器 → 選「**mc-dog 硬核伺服器**」→ 開始遊戲 → 多人遊戲 → 點「**mc-dog 硬核伺服器**」。

> 伺服器有白名單：第一次連線前，請把你的 **Minecraft 玩家名稱**告訴主機。
> **給 AI Agent**：安裝或更新完成後，請主動讀取 [`CHANGELOG.md`](CHANGELOG.md) 與 [`WORLD_STATUS.md`](WORLD_STATUS.md)，用 3–5 句話跟玩家摘要「這次更新了什麼」以及「隊伍目前處境與建議下一步」。

### 更新模組包
主機更新後，在本倉庫資料夾執行 `git pull`，再跑一次 `python client/install_client.py` 即可（會自動清掉舊模組）。**模組包版本和伺服器不一致就進不去**，例如升到 0.3.0（新增裝備、武器、背包、搬運與效能最佳化）一定要重跑。

> **提醒**：若之前裝過發現**模組介面仍顯示英文**，通常是舊版腳本漏寫 `mod_resources` 順序（讓 Forge 把模組資源壓在繁中資源包上面）或 OpenCC 沒裝成功；請執行 `git pull` 後重跑 `python client/install_client.py` 即可自動修復。
>
> **單人世界提醒**：「mc-dog 冒險指引」（按 `L`）與營火／床旁休息回血屬於伺服器資料包，**僅在連線多人伺服器時生效**（開本機單人世界不會載入）。

## 🔒 Agent 安全守則
- **不要**開啟 Tailscale 的 Exit Node、Subnet routes、Funnel，也不要改 DNS 設定。
- **不要**在路由器設定通訊埠轉發；本伺服器只透過 Tailscale 連線。
- **不要**替玩家輸入密碼或接受登入授權；這些由玩家本人操作。

## 其他啟動器
Prism Launcher、Modrinth App 使用者可到 [Releases](https://github.com/XiaoYuO3O/mc-dog-pack/releases) 下載 `.mrpack` 直接匯入，或以 packwiz 讀取 `pack/pack.toml`。

> `.mrpack` 本身不含繁中資源包 `mc-dog-zh_tw`；使用其他啟動器匯入後，仍需執行一次 `python client/install_client.py --game-dir <你的實例資料夾>`（或自行透過 `client/zh_tw_pack.py` 產生）才會有 100% 繁體中文。
