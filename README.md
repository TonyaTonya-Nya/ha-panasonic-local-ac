# Panasonic Local AC (TaiSEIA 101)

輕量級 Home Assistant 純本地整合，透過區網 **TaiSEIA 101（UPnP SOAP `SetSaanet` / TCP `57223`）** 直接控制台灣 Panasonic 智慧空調（如 `PIOT-V2` / `CZ-T006` / UX・VX・UJ・RX 等支援本地連線之機型）。

- **100% 純本地**：不含任何雲端 API、帳號密碼或外網連線程式碼，零第三方 PyPI 依賴
- **韌體相容**：直接透過 `/device.xml` 與 `ALL_STATES (0x08)` 初始化與輪詢，不受 `PIOT-V2 SW_VER 2.0.5` 拒絕 `REG_REGISTER (0x00)` / `REG_SERVICES (0x07)` 影響
- **能源儀表板支援**：讀取 `0x28` 累計用電計數（0.1 kWh 步進）並提供即時功率（W）

## 支援實體

| 平台 | 實體 |
| --- | --- |
| `climate` | 開關、6 模式（冷氣／除濕／清淨／自動／暖氣／舒適冷房）、16–30°C、風量（自動／1–5 檔）、上下與左右風向、預設模式（舒適冷房／急速／舒眠） |
| `switch` | `nanoeX`、`ECONAVI`、`乾燥防霉`（相容 `0x17` / `0x56`）、`自體淨`、`急速`、`舒眠`、`操作提示音` |
| `select` | `動向感應`、`機體燈光` |
| `sensor` | `室內溫度`、`室外溫度`、`即時功率 (W)`、`累計用電量 (kWh)`、`PM2.5 (µg/m³)`、`錯誤碼` |
| `binary_sensor` | `濾網清洗通知` |
| `number` | `定時開機`（`0x0B`，0–1440 分鐘）、`定時關機`（`0x0C`，0–1440 分鐘） |

## 安裝方式

1. 透過 Home Assistant **Marketplace / HACS** 新增自訂儲存庫（類別選 `Integration`）並下載，或手動複製 `custom_components/panasonic_local_ac` 至 `/config/custom_components/`
2. 重新啟動 Home Assistant
3. 前往「設定 → 裝置與服務 → 新增整合」，搜尋 **Panasonic Local AC (TaiSEIA)**，輸入冷氣區網 IP 與通訊埠（預設 `57223`）即可完成
