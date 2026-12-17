# mc-dog 硬核模組包（Forge 1.20.1）

給 2–5 位朋友一起玩的硬核生存模組包。伺服器由主機架設，朋友透過 **Tailscale** 私人網路連線（不對外開放通訊埠）。

- **版本**：Minecraft **1.20.1**＋Forge **47.4.29**，共 19 個模組（全部來自 Modrinth，本倉庫不含任何 jar）
- **生存守則**：溫度（Cold Sweat）＋口渴（Thirst Was Reclaimed）、**關閉自然回血**、死亡會掉物品
- **死亡懲罰**：倒地 120 秒內隊友可救起（Hardcore Revival）；死亡重生後虛弱 3 分鐘（Reliable Requiem）
- **戰鬥與冒險**：Epic Fight 動作戰鬥、YUNG's Better Dungeons、When Dungeons Arise、The Aether、The Undergarden、Biomes O' Plenty、Alex's Caves

## 🤖 給 AI Agent：幫朋友裝好就能玩

照順序執行。**登入、接受分享連結這兩步必須由玩家本人操作**，Agent 只負責安裝與設定。

### 0. 前置條件（先確認）
- 已安裝**官方 Minecraft 啟動器**，並用**正版帳號登入過一次**（會產生 `.minecraft/launcher_profiles.json`）
- 有 `git` 與 **Python 3.11 以上**

### 1. 安裝 Tailscale
| 系統 | 指令 |
|---|---|
| Windows | `winget install --id Tailscale.Tailscale -e` |
| macOS | `brew install --cask tailscale`（或從 App Store 安裝 Tailscale） |

安裝後請**玩家本人**：
1. 開啟 Tailscale，用自己的帳號登入（Google / Microsoft / GitHub 皆可）。
2. 點開主機傳給你的**節點分享連結**並接受，你的 Tailscale 裡就會出現名為 `mc-dog` 的機器。

### 2. 下載本倉庫並安裝用戶端
先**完全關閉 Minecraft 啟動器**，再執行：
```bash
git clone https://github.com/XiaoYuO3O/mc-dog-pack.git
cd mc-dog-pack
python client/install_client.py
```
腳本會：找 Java 17（優先用啟動器內建的）→ 從 Forge 官方網站安裝 Forge 47.4.29 → 從 Modrinth 下載 19 個模組並核對雜湊 → 在啟動器新增啟動檔「**mc-dog 硬核伺服器**」（使用獨立遊戲資料夾，不會動到其他模組包）→ 自動從 Tailscale 找到 `mc-dog` 並加進多人遊戲清單。

找不到伺服器時，向主機要位址（`100.x.y.z`）後改用：
```bash
python client/install_client.py --server 100.x.y.z
```

### 3. 進入遊戲
打開 Minecraft 啟動器 → 選「**mc-dog 硬核伺服器**」→ 開始遊戲 → 多人遊戲 → 點「**mc-dog 硬核伺服器**」。

> 伺服器有白名單：第一次連線前，請把你的 **Minecraft 玩家名稱**告訴主機。

### 更新模組包
主機更新後，在本倉庫資料夾執行 `git pull`，再跑一次 `python client/install_client.py` 即可（會自動清掉舊模組）。

## 🔒 Agent 安全守則
- **不要**開啟 Tailscale 的 Exit Node、Subnet routes、Funnel，也不要改 DNS 設定。
- **不要**在路由器設定通訊埠轉發；本伺服器只透過 Tailscale 連線。
- **不要**替玩家輸入密碼或接受登入授權；這些由玩家本人操作。

## 其他啟動器
Prism Launcher、Modrinth App 使用者可到 [Releases](https://github.com/XiaoYuO3O/mc-dog-pack/releases) 下載 `.mrpack` 直接匯入，或以 packwiz 讀取 `pack/pack.toml`。
