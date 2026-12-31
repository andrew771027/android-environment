# 測試指南 — cf-0.3

使用 importlib 模式可收集 187 個單元與 3 個整合案例。單元測試使用模擬指令、暫存程序與合成映像，不啟動 Android。程序測試需要使用 ps 與傳送訊號的權限。兩個 emulator 案例需要 SDK、baseline AVD 與已開機的 emulator。另一個案例需明確啟用並連接已開機的 Cuttlefish。

## 準備環境

[pyproject.toml](../pyproject.toml) 要求 Python 3.11 或更新版本。Poetry 的 `dev` 依賴群組包含 pytest >= 9.1.1 且 < 10.0.0，以及 pre-commit >= 4.6.2 且 < 5.0.0。可用 `poetry install` 安裝，或用下列 venv 指令安裝 pytest。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install 'pytest>=9.1.1,<10.0.0'
```

`make test-unit` 與 `make test-integration` 優先使用 `.venv/bin/python`，否則使用 `python3`。可指定 `PYTHON=/path/to/python`。已有 `.venv` 時可用 `source script.sh` 啟用。

## 執行指令

[pytest.ini](../pytest.ini) 已設定 `--import-mode=importlib`，可同時收集單元與整合目錄中的 `test_cuttlefish_deployment.py`，不必另設環境變數。

```bash
python -m pytest --collect-only -q tests
```

| 範圍 | 指令 | 案例數 | 需求 |
| --- | --- | --- | --- |
| 單元 | `make test-unit` | 187 | Python、pytest、Bash；不需啟動 emulator |
| 單元詳細輸出 | `python -m pytest -v -m "not integration" tests` | 187 | 同上 |
| 整合 | `make test-integration` | 3 | 兩項 emulator 檢查與一項選用的 Cuttlefish 檢查 |
| Device capabilities | `python -m pytest -v tests/test_capabilities.py` | 11 | 模擬裝置 |
| Cuttlefish 單元 | `make -f Makefile.cuttlefish cf-test-unit` | 25 | 其中 3 項需要 Linux |
| Cuttlefish 整合 | `make -f Makefile.cuttlefish cf-test-integration` | 1 | 預設跳過 |
| Build Tools helpers | `python -m pytest -v tests/test_build_tools.py` | 6 | 使用暫存檔，不需真實 Build Tools |
| Smoke helpers / runner | `python -m pytest -v tests/test_smoke.py` | 19 | Fake ADB，不啟動 emulator |
| Process helpers | `python -m pytest -v tests/test_process.py` | 13 | 可檢查及終止測試程序 |
| Hosted CI helpers | `python -m pytest -v tests/test_hosted_ci.py` | 8 | Fake SDK 路徑與 KVM 檔案 |
| CI cleanup | `python -m pytest -v tests/test_ci_cleanup.py` | 7 | Fake scripts、暫存程序 |
| Physical-device helpers / scripts | `python -m pytest -v tests/test_physical_device.py` | 24 | Fake ADB／Fastboot，不需硬體 |
| USB helpers / Linux entry point | `python -m pytest -v tests/test_usb.py` | 13 | Fake USB commands 與 Linux 入口模擬 |
| ADB connection helpers | `python -m pytest -v tests/test_adb_connection.py` | 13 | Fake ADB；不需連接裝置 |
| Multi-device inventory / selection | `python -m pytest -v tests/test_multi_device.py` | 12 | Fake ADB，不需連接裝置 |
| ADB ↔ Fastboot lifecycle | `python -m pytest -v tests/test_bootloader.py` | 11 | Fake ADB／Fastboot 與暫存狀態檔 |
| 全部 | `python -m pytest -v tests` | 190 | 整合案例所需環境 |

`integration` marker 只分類測試，不會依主機環境自動跳過。單元與整合測試可分開執行。

## 單元測試涵蓋範圍

| 測試檔 | 案例數 | 驗證內容 |
| --- | --- | --- |
| [test_emulator_lib.py](../tests/test_emulator_lib.py) | 6 | 第一台 online emulator 的 serial、沒有 emulator、boot property、等待超時 |
| [test_kvm.py](../tests/test_kvm.py) | 4 | KVM 路徑存在／缺少、acceleration 指令成功／失敗 |
| [test_headless.py](../tests/test_headless.py) | 9 | 固定 serial、boot readiness、等待成功／超時、AVD 名稱解析、start／status／stop 的 ADB-listing 失敗處理 |
| [test_acceleration.py](../tests/test_acceleration.py) | 6 | macOS acceleration 成功／失敗、emulator 存在／缺少、macOS dispatch、缺少 emulator 時提前返回 |
| [test_build_tools.py](../tests/test_build_tools.py) | 6 | Package ID、versioned directory、目錄存在／缺少、三個 required executables、缺少 zipalign |
| [test_smoke.py](../tests/test_smoke.py) | 19 | 六項檢查、ADB 失敗但輸出有效、runner 成功／失敗 |
| [test_process.py](../tests/test_process.py) | 13 | 存活判斷、PID parsing、安全值檢查、TERM、KILL fallback、EXIT trap |
| [test_hosted_ci.py](../tests/test_hosted_ci.py) | 8 | Linux x86_64 限定、SDK root 優先序與缺少值、KVM 檔案存在與存取；不執行 preflight entry point |
| [test_physical_device.py](../tests/test_physical_device.py) | 24 | ADB discovery、emulator exclusion、authorized／unauthorized／offline、單台與多台 selection、model／SDK、Fastboot presence、三個 script entry points |
| [test_usb.py](../tests/test_usb.py) | 13 | USB 工具與輸出、group／rule helpers、Linux／Darwin／Windows 主機判定、模擬 Linux 腳本入口 |
| [test_ci_cleanup.py](../tests/test_ci_cleanup.py) | 7 | 啟動前失敗不 stop、啟動後失敗清理、成功、cleanup failure、保留原錯誤、拒絕無關程序、無 ADB ready 時清理 |
| [test_adb_connection.py](../tests/test_adb_connection.py) | 13 | ADB 狀態與缺少 serial、指定 serial 重連、server 重啟、等待成功／超時、重連後由 offline 變為 device |
| [test_multi_device.py](../tests/test_multi_device.py) | 12 | Inventory 狀態、ready 篩選、唯一或多台候選、指定 serial 存在與狀態、CLI／環境 serial 衝突與腳本入口的衝突診斷 |
| [test_bootloader.py](../tests/test_bootloader.py) | 11 | ADB／Fastboot readiness、兩種 reboot、等待成功／超時、helper 往返與 cycle script 入口 |

Mock 將假的 `adb`、`emulator` 或 `uname` 放在子程序 `PATH` 最前面。KVM 路徑測試使用一般暫存檔，不是 `/dev/kvm`。Build Tools 案例使用暫存目錄與 `exit 0` executable stubs，不執行真實 binary。Timeout 案例仍會真正 `sleep`。

Headless status 的 ADB 失敗案例執行真正的 entry point，確認退出碼 1 且不誤報 `STOPPED`。其他 headless helper 案例未涵蓋 offline、missing serial 或錯誤 AVD。Desktop timeout 以 Bash `if` 包裝等待函式，最後一行 `TIMEOUT` 才是失敗分支依據；headless 等待案例直接檢查退出碼。

Bootloader 測試以同一 serial 與暫存狀態檔模擬兩種模式。成功案例的狀態立即切換，超時案例在等待期間維持原狀。pytest 未涵蓋實機重啟延遲、ADB／Fastboot serial 不同、工具命令卡住或 `wait_for_android_boot` helper。

## Cuttlefish 測試範圍

[單元案例](../tests/unit/test_cuttlefish_deployment.py) 檢查封存檔與雜湊、重複建立、映像異動、fleet 群組與連接埠，以及模擬 ADB 的開機、逾時、SDK 和 Package Manager。這些案例沒有執行完整安裝或啟動流程。

[整合案例](../tests/integration/test_cuttlefish_deployment.py) 需依[部署指南](cuttlefish/cf-0.3-deployment.md#6-tests) 設定 `CF_RUN_INTEGRATION=1` 和 `CF_ADB_BIN`。它從唯一的群組與執行個體取得 ADB serial，以 30 秒期限檢查開機、SDK 和套件管理員，再確認 fingerprint 與 ABI 非空。它不建立裝置或執行 adb connect。

## Emulator 整合案例

[test_emulator_integration.py](../tests/test_emulator_integration.py) 檢查：

1. `emulator -list-avds` 包含硬編碼的 `cookbook_pixel_api_36`。
2. 第一台 ADB 狀態為 `device` 的 emulator 回報 `sys.boot_completed=1`。

案例不安裝 SDK、不建立 AVD、不啟動或停止 emulator。先完成 [setup](./setup.md)，在自己的 terminal 啟動：

```bash
make create-avd
make headless-start
make test-integration
```

若已有 ready emulator，直接執行整合測試即可；headless start 會拒絕重複啟動。桌面模式可用 `make emulator-start`。

AVD listing 與 boot 案例彼此獨立，不能證明正在執行的是設定中的 AVD，也不檢查 headless flags、固定 serial、acceleration 或 shutdown。

## cf-0.3 整合測試重驗（2026-12-30）

macOS Intel 上更新 pytest.ini 後，直接收集 190 項。執行 `make headless-start` 後，確認 `cookbook_pixel_api_36` 在 `emulator-5554` 就緒。`make test-integration` 結果為 2 通過、1 跳過、187 未選取。兩項 emulator 檢查均通過，未啟用 Ubuntu Cuttlefish 整合案例。測試後已確認 ADB 清單為空。

## cf-0.3 文件同步初驗（2026-12-30）

macOS Intel，來源版本 f6c6e7d、測試版本 f97c232。初驗時手動指定 importlib 模式，以避開同名檔案的收集衝突。

| 指令 | 結果 |
| --- | --- |
| `python -m pytest --collect-only -q tests` | 收集 190 項 |
| `make test-unit`（允許本機程序存取） | 184 通過、3 項 Linux staging 跳過、3 項整合未選取 |
| `make test-integration`（允許本機 ADB 存取） | AVD 清單通過，無 online emulator 導致開機檢查失敗，Cuttlefish 跳過，187 項未選取 |
| `make -f Makefile.cuttlefish cf-test-unit`（沙箱內） | 兩次各 21 通過、3 跳過、1 失敗。首次 Package Manager 案例收到 BOOT_TIMEOUT，第二次 test_ready 失敗，原因待確認 |
| `make -f Makefile.cuttlefish cf-test-integration` | 未啟用，1 項跳過 |

部署目標僅以 Make dry run 核對入口。本次未啟動 emulator，未在 Fusion／Ubuntu 驗證 KVM、APT、真實 AOSP 映像、CVD 啟動或 ADB 就緒。歷史環境見 [VMware 排查紀錄](cuttlefish/cuttlefish-vmware-troubleshooting.md)。

## v0.5.4 文件同步驗證（2026-12-11）

在 macOS Intel 上使用 Python 3.14.8、pytest 9.1.1。

| 指令或檢查 | 結果 |
| --- | --- |
| `.venv/bin/python -m pytest --collect-only -q tests` | 收集 153 個案例，包含 151 個單元與 2 個 emulator 整合案例 |
| `make test-unit`（允許本機程序存取） | 151 通過、2 未選取 |
| `make test-integration` | 2 失敗、151 未選取。本機可存取 ADB 後，仍未列出 baseline AVD 或任何 online emulator |
| `bash -n` 檢查 `scripts/` 下的 Git 追蹤腳本 | 47 支通過 |
| `poetry check --lock` | 通過 |
| 以 fake ADB／Fastboot 執行 Make 入口 | 驗證 enter、Fastboot visibility check、exit、cycle、環境變數 serial 回退、缺少 serial、錯誤 ADB serial 及 Fastboot 前置狀態不符 |

沙箱內另有 4 個程序管理與清理案例失敗，允許本機程序存取後全部通過。整合測試需要已開機的 emulator，本次未建立 AVD 或啟動 emulator。實機 USB、Fastboot 與模式往返仍待驗證。 [模式切換指南](./adb-fastboot-lifecycle.md)

## v0.5.3 文件同步驗證（2026-12-09）

在 macOS Intel 上使用 Python 3.14.8、pytest 9.1.1。整合測試沿用已開機的 emulator。

| 指令或檢查 | 結果 |
| --- | --- |
| `.venv/bin/python -m pytest --collect-only -q tests` | 收集 142 個案例，包含 140 個單元與 2 個整合案例 |
| `make test-unit`（允許本機程序存取） | 140 通過、2 未選取 |
| `make test-integration`（允許本機 ADB 存取） | 2 通過、140 未選取 |
| `bash -n` 檢查 `scripts/` 下的 Git 追蹤腳本 | 43 支通過 |
| `poetry check --lock` | 通過 |
| 以 fake ADB 執行 Make 入口 | 驗證裝置清單、單筆清單的指定／環境／自動選擇、多台 ready、serial 衝突、指定 serial 缺少／offline、無 ready 裝置，以及預設 ADB 檢查與實機自動選擇 |

Fake ADB 額外重現一項既有程式問題。當 inventory 依序包含 ready 實機、ready emulator 與 offline 裝置時，選擇前兩者任一 serial 都曾在類型查詢以 SIGPIPE 結束。腳本退出碼為 141，Make 退出碼為 2。pytest 的成功選擇案例測試 helper，因此未捕捉腳本最後的類型查詢問題。 [多裝置指南](./multi-device.md)

這次未使用真實多裝置或實機驗證清單、選擇及 ADB 復原。整合案例僅檢查 AVD 清單與 emulator 開機狀態。

## v0.5.2 文件同步驗證（2026-12-01）

在 macOS Intel 上以 Python 3.14.8、pytest 9.1.1 驗證。整合測試沿用已開機的 emulator。

| 指令或檢查 | 結果 |
| --- | --- |
| `python3 -m pytest --collect-only -q tests` | 收集 130 個案例，包含 128 個單元與 2 個整合案例 |
| `make unit-test`（允許本機程序存取） | 128 通過、2 未選取 |
| `make integration-test`（允許本機 ADB 存取） | 2 通過、128 未選取 |
| `bash -n` 檢查 `scripts/` 下所有 Shell 腳本 | 40 支通過 |
| `poetry check --lock` | 通過 |
| 以 fake ADB 執行新 Make targets | 驗證 `adb-connection` 的四種狀態、`adb-recover` 的 offline 重連與 missing 重掃，以及 `adb-server-restart` |

沙箱內首次執行時，4 個程序管理及清理案例失敗，整合案例中的 `adb devices` 也以非零狀態結束。上表記錄允許本機程序與 ADB 存取後的重驗結果。

13 個新增 pytest 案例直接呼叫 helper。等待成功案例只驗證最終結果，因此未捕捉輪詢使用字面值 `{serial}` 的問題。腳本的自動選擇、復原失敗及升級到 server restart 的路徑尚未完整驗證。此次未實測實機 RSA／復原、Python 3.11 或真實 `avdmanager` 的 `devices.xml` 診斷路徑。

## v0.5.1 文件同步驗證（2026-11-23）

| 指令 | 結果 |
| --- | --- |
| `python3 -m pytest --collect-only -q tests` | 117 個案例，包含 115 個單元與 2 個整合案例 |
| `python3 -m pytest -q tests/test_usb.py` | 13 個案例通過 |
| `bash -n` 檢查 `scripts/` 下所有 Shell 腳本 | 37 支通過 |
| `make usb-diagnostics` | macOS 退出碼 0，顯示主機資訊 |
| `make unit-test`（允許本機程序存取） | 115 個案例通過，2 個未選取 |
| `make integration-test`（允許本機 ADB 存取） | 2 個案例通過，115 個未選取 |

沙箱內的單元測試有 4 個程序與清理案例失敗，整合測試有 1 個案例因 ADB 無法啟動而失敗。USB 驗證使用模擬裝置輸出，並執行 macOS Make 入口，未使用實體手機。

## v0.5.1 歷史驗證紀錄（2026-11-11）

2026-11-11，macOS Intel 工作區使用 Python 3.14.8、pytest 9.1.1；Make 選用 `python3`。

| 指令 | 結果 |
| --- | --- |
| `python3 -m pytest --collect-only -q tests` | 115 cases：113 unit、2 integration |
| `make unit-test`（允許本機程序存取） | `113 passed, 2 deselected in 30.99s` |
| `python3 -m pytest -q tests/test_usb.py` | `11 passed in 0.17s` |
| `make integration-test`（允許本機 ADB 存取） | `2 passed, 113 deselected in 0.36s` |
| `bash -n` 檢查 `scripts/` 下所有 Shell 腳本 | 37 支中 36 支通過；`usb_diagnostics.sh` 第 107 行 unexpected end of file |
| `make usb-diagnostics` | Permission denied；Make exit 2，尚未執行 script |

首次沙箱 unit 為 `4 failed, 109 passed, 2 deselected in 64.50s`；失敗集中於 process／owned cleanup，且 owned cleanup 回報 `/bin/ps: Operation not permitted`。首次 integration 為 `1 failed, 1 passed, 113 deselected in 1.27s`，失敗於 `adb devices` 非零退出碼。Unit 重驗使用允許檢查及終止自身暫存程序的權限，不啟動 emulator。上述 integration 重驗使用允許本機 ADB 存取的權限，使用既有 emulator，未啟動或停止它。

當時的 USB 測試共有 11 個案例，尚未執行腳本入口。後續修正與目前測試限制見上方紀錄及 [USB diagnostics](./usb-diagnostics.md)。

## v0.5.0 歷史驗證紀錄

2026-11-05，macOS Intel 工作區使用 Python 3.14.8、pytest 9.1.1；Make 選用 `python3`。

| 指令 | 結果 |
| --- | --- |
| `python3 -m pytest --collect-only -q tests` | 104 cases：102 unit、2 integration |
| `make unit-test` | `102 passed, 2 deselected in 51.36s` |
| `make integration-test` | `2 passed, 102 deselected in 0.24s` |
| `bash -n` 檢查 `scripts/` 下所有 Shell 腳本 | 35 支全部通過 |

首次沙箱執行 unit 為 `98 passed, 4 failed, 2 deselected`，失敗位於程序清理案例；其中 owned cleanup 明確回報 `/bin/ps: Operation not permitted`。首次 integration 為 `1 passed, 1 failed, 102 deselected`，ADB listing command 失敗。上表的重驗使用允許本機程序與 ADB 存取的權限。Unit 不啟動 Android emulator；整合案例使用既有 emulator，本次未啟動或停止它。

新增的 24 個實機相關案例全都使用 fake tools。涵蓋 Fastboot script 的 positional serial 優先序、空參數回退至 `DEVICE_SERIAL`、缺少裝置與錯誤 serial；ADB check 的自動／指定 serial、authorized／unauthorized／offline；facts script 的自動／指定 serial；以及多台 authorized device helper 拒絕選擇。

尚未實測實機 USB／RSA 授權、真實 Fastboot、網路 ADB、Linux/KVM、Apple Silicon、完整 start／smoke／stop 或新增的 desktop `-gpu software` 啟動。Facts entry point 沒有失敗路徑與全部輸出欄位的 assertions；ADB scripts 的 `DEVICE_SERIAL` fallback、多台選擇的 entry-point 訊息、ADB command 失敗與 CRLF 正規化也未完整涵蓋。既有兩個整合案例僅驗證 emulator，不能作為實機驗證結果。

## v0.4.6 歷史驗證紀錄

2026-10-29，macOS Intel 工作區使用 Python 3.14.8、pytest 9.1.1；Make 選用 `python3`。

| 指令 | 結果 |
| --- | --- |
| `python3 -m pytest --collect-only -q tests` | 80 cases：78 unit、2 integration |
| `make unit-test` | `78 passed, 2 deselected in 21.72s` |
| `make integration-test` | `2 passed, 78 deselected in 0.21s` |
| `bash -n` 檢查 `scripts/` 下所有 Shell 腳本 | 31 支全部通過 |

沙箱內首次 unit 為 `4 failed, 74 passed, 2 deselected`，失敗集中於需要 `ps` 的 process／owned cleanup 案例；整合為 `1 failed, 1 passed, 78 deselected`，失敗於本機 ADB 存取。其後以沙箱外權限重驗。整合使用既有 emulator，沒有為本次驗證啟動或停止它；unit 使用暫存 host processes，不啟動 Android emulator。

本次未執行真實完整 start／smoke／cleanup、GitHub-hosted Ubuntu/KVM、Apple Silicon、Gradle build 或 APK 安裝。未取得遠端 Actions run 結果，不把 workflow 設定存在視為 hosted 驗證通過。

八個新案例只測試 `scripts/lib/hosted_ci.sh`。`make hosted-ci-check` 入口目前有 `GItHUB_ACTIONS` 拼字與 `${detect_os}`／`${detect_arch}` 函式呼叫問題；workflow 並未呼叫該入口。AVD creation 的 listing failure、硬體 profile 與 post-create diagnostics 改動也沒有專屬自動化案例。詳見 [hosted emulator CI](./hosted-emulator-ci.md)。

## v0.4.5 歷史驗證紀錄

2026-10-22，使用 macOS Intel 工作區的 Python 3.14.8、pytest 9.1.1 執行。`make` 選用 `python3`，工作區沒有 `.venv`。

| 指令 | 結果 |
| --- | --- |
| `python3 -m pytest --collect-only -q tests` | 72 cases：70 unit、2 integration |
| `make unit-test` | `70 passed, 2 deselected in 28.33s` |
| `make integration-test` | `2 passed, 70 deselected in 0.21s` |
| `bash -n` 檢查 `scripts/` 下所有 Shell 腳本 | 29 支全部通過 |

Unit 不啟動 Android emulator，但需要沙箱外權限執行 `ps` 與程序生命週期檢查。整合測試使用既有 emulator，沒有為本次驗證啟動或停止它。

使用者提供的本次 CI log 顯示：已有 emulator 時 startup exit code 為 `1`，cleanup 顯示 `No emulator launched by this run; skipping stop` 且 exit code 為 `0`。這驗證了拒絕重複啟動的紀錄，不能當成完整 CI 成功執行的證據。

本次未重跑真實 `make smoke`、完整 `ci-headless-smoke` 啟停、Gradle build、APK 安裝、Linux/KVM 或 Apple Silicon。既有 v0.4.4 smoke 結果保留為歷史紀錄，不列為 v0.4.5 新驗證。

## v0.4.4 歷史驗證紀錄

2026-10-15，v0.4.4 文件更新時執行：

| 指令 | 結果 |
| --- | --- |
| `make unit-test` | `50 passed, 2 deselected in 17.86s` |
| `make integration-test` | `2 passed, 50 deselected in 0.20s` |
| `make smoke` | 六項檢查全部通過，退出碼 0；SDK `36`、model `sdk_gphone64_x86_64` |
| `make headless-status` | `READY: cookbook_pixel_api_36 (emulator-5554)`，退出碼 0 |
| `adb -s emulator-5554 emu avd name` | `cookbook_pixel_api_36` |

重驗使用使用者已啟動的 macOS Intel emulator。沙箱內 ADB 因 `Operation not permitted` 無法存取本機 server，造成初次整合與 smoke 失敗；改用沙箱外權限後，上述整合、smoke 與 status 均通過。這取代先前 AVD 空清單與 ADB 查詢失敗的驗證結論。

Unit 使用 fake tools，不依賴目前執行中的 emulator；本次未為 unit 測試停止該 emulator。未執行 `headless-smoke`、完整啟停、Gradle build、APK 安裝、Linux/KVM 或 Apple Silicon 驗證。`headless-status` 通過確認 serial 的 readiness 與 AVD identity，不證明既有 emulator 使用 headless flags 啟動。

## v0.4.3 歷史驗證紀錄

2026-10-08，在目前 macOS Intel 工作區執行：

| 指令 | 結果 |
| --- | --- |
| `make unit-test` | `28 passed, 2 deselected in 8.89s` |
| `make integration-test` | `2 passed, 28 deselected in 0.19s` |
| `make validate-build-tools` | Build Tools 36.0.0 目錄與 required executables 檢查通過 |

Mock 執行沒有啟動 emulator；整合測試使用既有 online emulator。上述結果均退出碼 0。`deselected` 是 marker 排除的案例，不是失敗或自動 skip。

本次沒有執行 Gradle build、APK 安裝、真實 Linux/KVM、Apple Silicon、完整 emulator 啟停或 provisioning 端到端測試。Build Tools validator 只檢查 Java command、目錄與執行權限，未執行工具。

## 已知限制

已修正 acceleration helper 的 `return`、boot 失敗測試的函式名稱與引號，以及 runner 的 `set -euo pipefail`。Smoke helpers 在正規化輸出前明確檢查 ADB 退出碼，不依賴呼叫端 shell options。新增回歸案例確認這些失敗路徑。

Build Tools 案例不涵蓋不可執行的 binaries、installer 的 SDK command 呼叫、部分安裝修復或完整 validator 流程。Smoke runner 與本機 CI wrapper 已實作；`.github/workflows/ci.yml` 已設定 Shell checks、unit selection 與 JUnit artifact upload；另有獨立 hosted emulator workflow；遠端執行結果尚待驗證。APK build verification 尚未實作。

Mock 已包含 smoke runner 成功／失敗，以及 headless start／stop 的 ADB-listing 失敗路徑。CI wrapper 的測試使用替代 start／stop／smoke scripts，沒有跑完整真實 Android 啟停，也未涵蓋 signal delivery、所有 PID reuse 與實際 emulator command-line 變化。Smoke 不驗證 AVD identity；詳見 [smoke test](./smoke-test.md)。

## 排查失敗

| 問題 | 處理方式 |
| --- | --- |
| 找不到 pytest | 確認 Make 選用的 Python 已安裝 pytest |
| SDK 工具缺少 | 檢查 `PATH`，執行 `make doctor` |
| AVD 缺少 | 執行 `make create-avd`，確認名稱符合整合案例預期 |
| ADB 空清單 | 啟動 emulator，查看啟動輸出與 log |
| Boot property 不是 `1` | 等待開機，檢查 emulator log |
| `ps: Operation not permitted` | 在允許檢查本機測試程序的環境執行 lifecycle tests |
| CI 報已有 emulator，最後 `Error 1` | 改用 `make smoke` 測既有實例，或先自行關閉它再跑 CI；cleanup 成功不會清除啟動失敗 |
| Build Tools validator 失敗 | 確認版本目錄與三個 executable；見 [Build Tools](./build-tools.md) |

## Release 檢查

依 [commit_manual.md](../commit_manual.md)，更新 source、tests、README、docs、roadmap 與 project version，分別驗證 mock 與整合案例。Release tag 應指向包含已驗證內容的 release commit；修改中的工作區不會被 tag 收錄。這次文件更新沒有建立 commit 或 tag。
