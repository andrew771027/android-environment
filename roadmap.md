# Android Environment roadmap

目前文件與 `pyproject.toml` 的目標版本為 **v0.6.1**。已實作表示原始碼存在；實測範圍與限制請見 [testing](./docs/testing.md)。

| 版本 | 範圍 | 狀態 |
| --- | --- | --- |
| v0.1 | SDK、ADB、fastboot、emulator、AVD、doctor | 已實作基本 workstation tooling |
| v0.2 | API 設定、host-to-image mapping、跳過已安裝套件、環境驗證 | 已實作；SDK package revisions 未鎖定 |
| v0.3 | Desktop start、boot wait、status、stop、reset | 已實作；選第一台 online emulator，不檢查 AVD identity |
| v0.4.0 | Linux x86_64／KVM host check | 已實作；缺少真實 Linux/KVM 驗證 |
| v0.4.1 | 固定 port／serial 的 headless lifecycle、AVD identity check | 已實作 |
| v0.4.2 | macOS headless、跨平台 acceleration dispatch、status ADB 錯誤處理 | 已實作 |
| v0.4.3 | 選用 Build Tools 安裝／驗證、integration-test Make target | 已實作 |
| v0.4.4 | 六項 runtime smoke checks、headless-smoke | 已實作；不自動停止 emulator |
| v0.4.5 | 本機 CI runner、PID tracking、owned cleanup、退出碼處理 | 已實作 |
| v0.4.6 | 獨立 hosted emulator workflow、Ubuntu 24.04／KVM provisioning、diagnostic artifacts | 已實作；遠端執行尚待驗證 |
| v0.5.0 | 實機 ADB discovery、authorization、device facts、Fastboot visibility；desktop software GPU | 已實作；實機尚待驗證 |
| v0.5.1 | Host USB diagnostics helpers 與 Make 入口 | Linux 入口已實作，macOS 入口只檢查工具 |
| v0.5.2 | ADB 連線狀態與復原、AVD 建立診斷 | 已實作 |
| v0.5.3 | ADB 裝置清單與多裝置選擇 | 已實作 |
| v0.5.4 | ADB 與 Fastboot 模式切換流程 | 已實作 |
| v0.5.5 | Device Capability Detection | 已實作，涵蓋裝置屬性、螢幕與功能清單 |
| v0.6.0 | Provisioning Foundation | 已實作唯讀模式偵測與 Fastboot 資訊查詢 |
| **v0.6.1** | **Factory Image Inspection & Validation** | **目前目標，184 個單元案例、2 個整合案例** |
| v1.0 | 可重現 Mac／Linux workstation、emulator／physical Pixel、health check、CI verification | 長期目標 |

## v0.6.1 Factory Image Inspection & Validation

- `make factory-image-inspect` 讀取已解壓目錄的 metadata、分割區名稱、大小與 SHA-256。Python CLI 支援 JSON 輸出。
- `make factory-image-validate` 比對指定的產品名稱，預設要求 `boot` 和 `vbmeta`，並檢查所有映像檔大小。新增 15 個離線案例。
- 本版不會自動比對連線裝置、驗證簽章或刷機。後續規劃為 build 相容性檢查。詳見 [Factory Image](./docs/factory-image.md)。

## v0.6.0 Provisioning Foundation

- `make provisioning-check` 依序檢查指定 serial 的 ADB 與 Fastboot 狀態。Fastboot 模式會查詢 product、current-slot 與 unlocked，無法辨識模式時回傳失敗。
- 新增 7 個模擬案例，涵蓋模式判斷與 Fastboot 變數。此命令不會重啟、解鎖或寫入裝置。詳見 [Provisioning Foundation](./docs/provisioning-fundation.md)。

## v0.5.5 Device Capability Detection

`make device-capabilities` 讀取 Android 裝置資訊，新增 11 個模擬案例。詳見 [Device capabilities](./docs/device-capabilities.md)。

## v0.5.4 範圍

- 新增 `make bootloader-enter`、`make bootloader-exit` 與 `make bootloader-cycle`，針對同一 serial 切換 ADB 與 Bootloader Fastboot。
- 切換前檢查來源模式，重啟後輪詢目的模式。Fastboot 預設等待 30 秒，ADB 預設等待 60 秒。ADB 成功以 transport 狀態 `device` 為準。 [模式切換指南](./docs/adb-fastboot-lifecycle.md)
- 新增 11 個 fake ADB／Fastboot 單元案例，涵蓋 readiness、等待超時、reboot 與完整往返。實機模式切換待驗證。 [測試紀錄](./docs/testing.md)

## v0.5.3 範圍

- 新增 `make device-inventory` 與 `make device-select`，列出 ADB serial、類型與狀態，支援指定 serial 或自動選擇唯一 ready 裝置。指定 serial 與 `DEVICE_SERIAL` 不一致時回報錯誤。 [多裝置指南](./docs/multi-device.md)
- 修正 `adb-connection` 在 serial 留空時的實機自動選擇，以及 `adb-recover` 的等待輪詢。 [ADB 連線與復原](./docs/adb-connection.md)
- Make 預設執行 `adb-connection`，預設 serial 為 `emulator-5554`。測試入口為 `make test-unit` 與 `make test-integration`。
- 新增 12 個 fake-ADB 案例，驗證清單、ready 篩選、指定裝置與 serial 衝突。 [測試紀錄](./docs/testing.md)

## v0.5.2 範圍

- 新增 `make adb-connection`、`make adb-recover` 與 `make adb-server-restart`，依指定 serial 診斷 ADB 狀態並在適用時嘗試復原。自動選擇和等待輪詢問題於 v0.5.3 修正。
- AVD 建立只在 `avdmanager` 成功且 image 的 `devices.xml` 路徑不存在時略過對應的兩種診斷訊息。其餘診斷與失敗退出碼照常保留。
- Python 最低版本為 3.11；pytest 與 pre-commit 移至 Poetry 的 dev 依賴群組。
- 新增 13 個 fake-ADB 單元案例，涵蓋狀態、重連、server 重啟與等待結果。實機復原與測試限制見 [testing](./docs/testing.md)。

## v0.5.1 範圍與待完成項目

- 新增 `scripts/lib/usb.sh`：Linux `lsusb`、plugdev、udev filename checks；macOS `system_profiler`；host support helper。
- `make usb-diagnostics` 在 Linux 列出 USB 裝置並檢查 plugdev 與 udev 規則檔名。在 macOS 檢查 `system_profiler` 是否存在。
- USB 測試收集 13 個案例，包含模擬 Linux 入口。待補 macOS 的 USB 清單輸出、udev 規則存在測試的回傳值斷言，以及實機驗證。

macOS 手動列出 USB 裝置的指令與各平台限制見 [USB diagnostics](./docs/usb-diagnostics.md)，本次結果見 [testing](./docs/testing.md)。SDK migration 不在此版本範圍內。

## v0.5.0 範圍

- `make physical-device-check SERIAL=`（未設定 `DEVICE_SERIAL` 時）：自動選擇唯一 authorized non-emulator ADB transport，或以 `SERIAL` 指定；檢查 ADB state。
- `make physical-device-facts`：列出 serial、manufacturer、model、product、codename、Android version、SDK 與 fingerprint。
- 三個 scripts 使用非空 positional serial，其次為 `DEVICE_SERIAL`；自動 ADB selection 不包含 `emulator-` prefix，也不驗證 transport 是否為 USB。
- `make fastboot-check SERIAL=`（未設定 `DEVICE_SERIAL` 時）：列出 Fastboot serials；用 `SERIAL=ABC123` 確認指定 serial；不執行 reboot、unlock 或 flash。
- 新增 24 個 fake-tool 單元案例。實機 USB／RSA、Fastboot 模式轉換與硬體診斷尚未驗證。
- Desktop 新啟動預設增加 `-gpu software`，由 `config/android.env` 的 `EMULATOR_NO_GPU_ACCERLATION` 控制；不套用至 reset 或既有 emulator。
- 延續 desktop、headless、hosted emulator CI 與選用 Build Tools 流程。

使用方式見 [physical devices](./docs/physical-device.md)、[Fastboot](./docs/fastboot.md) 與 [configuration](./docs/configuration.md)。Makefile 的 `.PHONY` 仍列出沒有 recipe 的 `fastboot-check`，實際可執行入口為 `fastboot-check`。

## v0.4.6 範圍

- 獨立 hosted workflow 使用 Ubuntu 24.04、既有 SDK、隔離的 `ANDROID_AVD_HOME` 與 KVM 權限設定。
- 安裝所需 packages、檢查 acceleration、建立並驗證 AVD，再以 `make hosted-emulator-ci` 執行 smoke 與 owned cleanup。
- `always()` 收集 runner／KVM／AVD／ADB diagnostics，並上傳 artifacts，保留七天。
- 新增八個 hosted helpers 單元案例；preflight 入口仍有已知缺陷，workflow 不呼叫它。
- AVD creation 檢查 listing 退出碼與硬體 profile，建立後缺少 AVD 時輸出路徑診斷。

詳見 [hosted emulator CI](./docs/hosted-emulator-ci.md)。原 `ci-headless-smoke` Make target 已改名為 `hosted-emulator-ci`。

## v0.4.5 延續功能

- `make hosted-emulator-ci`：啟動 headless emulator、等待 READY、執行 smoke，退出時嘗試清理。
- CI 使用專屬暫存 PID 檔，啟動前被拒絕時保留既有 emulator；啟動後即使 boot 失敗仍嘗試清理。
- `headless_stop.sh --owned`：檢查 PID 對應的程序命令、AVD 與 port，以 TERM／KILL 清理，不依賴 Android 開機完成。
- 手動 `headless-stop`：維持 readiness 與 AVD identity 檢查，ADB shutdown 後增加 PID fallback。
- 分開顯示 workflow 與 cleanup exit code；保留原始失敗，原流程成功但 cleanup 失敗時也回傳失敗。
- 新增 13 個 process 案例與 7 個 CI cleanup 案例。案例使用 fake commands 或一般 host processes，不啟動 Android emulator。

預設仍為 API 36、Google APIs image、AVD `cookbook_pixel_api_36` 與選用 Build Tools 36.0.0。既有 `make smoke` 和 `make headless-smoke` 行為不變。

## 驗證與後續工作

v0.6.1 執行結果、環境與歷史紀錄見 [testing](./docs/testing.md)。整合案例使用既有 emulator，只檢查 AVD listing 與 boot completion；不代表完整啟停、owned cleanup 或所有平台已實測。

後續工作包括：

- 真實 USB／RSA 授權、Fastboot visibility 與 ADB ↔ Fastboot 模式切換驗證、完成 macOS USB 清單輸出、ADB failure／timeout 處理與 facts 完整性檢查。
- 補實機 scripts 的失敗路徑及 Make entry-point 測試。
- `.github/workflows/ci.yml` 已修正目錄、Python 版本、Action references、unit selection 與 artifact 設定；獨立 emulator workflow 也已設定；仍需確認遠端 unit 與 emulator 執行結果。
- 修正 `hosted-ci-check` 的環境變數與函式呼叫，並補 entry-point 測試。
- 在 macOS Intel、Apple Silicon 與 Linux/KVM 驗證真實 start／smoke／stop、開機失敗與 signal 路徑。
- 補強程序身分與 PID reuse 處理、descendant supervision，以及 ADB calls 的 timeout。
- 修復部分 Build Tools 安裝、驗證實際工具執行，加入 Gradle build 與 APK 安裝測試。
- 評估 Android CLI migration 與完整 SDK revision locking。

## Release 狀態

依 [commit manual](./commit_manual.md)，release 需要 source、tests、README、docs、roadmap、project version 與驗證結果一致。工作區 project version 為 `0.6.1`。待建立 release commit 後，將 `v0.6.1` tag 指向該 commit。
