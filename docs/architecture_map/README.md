# Android Environment 架構圖

Home Lab **cf-0.3** 在 Intel Mac 上透過 VMware Fusion 執行 Ubuntu，再由 Ubuntu 透過 KVM 執行 Cuttlefish。測試端沿用 ADB，切換裝置時需要確認 ADB 在哪台主機執行，以及要選取哪個 serial。

歷史架構圖可參閱 [v0.1](map_v0.1.jpg) 和 [v0.2](map_v0.2.jpg)。

## 1. Cuttlefish 執行架構

下圖記錄 Home Lab 的一次成功開機。實線表示虛擬化與執行關係，虛線表示裝置管理與通訊。

```mermaid
flowchart TB
    Mac["MacBook Pro · Intel Core i7 · x86_64 · 32 GB RAM"] --> OS["macOS"]
    OS --> Fusion["VMware Fusion"]
    subgraph VM["Ubuntu Linux VM · Cuttlefish Host"]
        Linux["Ubuntu x86_64"] --> KVM["KVM"]
        Linux --> Tools["Host Tools · cvd / launch_cvd"]
        Linux --> ADB["ADB Client / Server"]
        subgraph CVD["Cuttlefish Virtual Device"]
            HW["Virtual CPU / Memory / Storage / Display"] --> Android["AOSP · Build 17174557 · Boot Completed"]
            Android --> Daemon["adbd"]
        end
        KVM --> HW
        Tools -.->|建立與啟動| HW
        ADB -.->|TCP 127.0.0.1:6520| Daemon
    end
    Fusion --> Linux
```

- [cf-0.1 Host Virtualization](../cuttlefish/cf-0.1-host-virtualization.md) 涵蓋第一層虛擬化，讓 VMware Fusion 在 macOS 上執行 Ubuntu。
- [cf-0.2 Nested Virtualization](../cuttlefish/cf-0.2-nested-virtualization.md) 涵蓋第二層虛擬化，讓 Ubuntu VM 取得硬體虛擬化能力，供 KVM 使用。
- [cf-0.3 Deployment](../cuttlefish/cf-0.3-deployment.md) 涵蓋映像檔部署、CVD 啟動與 Android 就緒驗證。

## 2. 三條工作流程

### Artifact Deployment Flow

準備同一個 Android CI build 的映像檔與 host tools。流程完成後，Ubuntu 上的工作目錄可供 CVD 啟動。

```mermaid
flowchart LR
    CI["Android CI"] --> Mac["macOS 瀏覽器下載"]
    Mac -->|SCP| Store["Ubuntu 儲存原始檔案"]
    Store --> Check["cf-validate<br/>核對 SHA-256 與封裝內容"]
    Check --> Stage["cf-create<br/>解壓與準備 CF_HOME"]
```

### Device Provisioning Flow

在 Ubuntu 專案根目錄執行 [Makefile.cuttlefish](../../Makefile.cuttlefish) 的目標。下圖從已安裝主機套件開始，列出首次部署順序。前一條流程的 `cf-create` 是檔案準備步驟，真正建立並啟動裝置的是 [cf-start](../../scripts/providers/cuttlefish/start.sh)。

```mermaid
flowchart TD
    Make["make -f Makefile.cuttlefish"] --> Host["cf-check-host · 檢查 Ubuntu 與 KVM"]
    Host --> Files["cf-validate → cf-create · 驗證與準備檔案"]
    Files --> Start["cf-start"]
    Start --> Fleet{"cvd fleet 為空？"}
    Fleet -->|否| Stop["停止部署，保留既有裝置"]
    Fleet -->|是| Create["cvd create · 啟動一台 Cuttlefish"]
    Create --> Boot["Android 開機中"]
    Boot --> Serial["從 cvd fleet 取得 serial"]
    Serial --> Connect["adb connect"]
    Connect --> Probe{"期限內通過就緒檢查？"}
    Probe -->|是| Ready["READY · 可執行測試"]
    Probe -->|否| Logs["部署失敗，檢查開機紀錄"]
```

[就緒檢查](../../scripts/common/wait_for_boot.sh) 針對選定的 serial 等待 ADB 狀態為 `device` 且 `sys.boot_completed=1`，再驗證 SDK 版本與 Package Manager 回應。單靠 ADB 連線成功還無法判定 Android 已可執行測試。

### Device Communication Flow

從 Mac 透過 SSH 進入 Ubuntu 後，在 Ubuntu 執行 ADB。圖中的 `127.0.0.1:6520` 是本次部署在 **Ubuntu 端**看到的裝置端點。每次啟動都從 fleet 取得實際 serial，埠號可能改變。

```mermaid
sequenceDiagram
    participant Mac as macOS SSH Client
    participant Shell as Ubuntu Shell
    participant ADB as Ubuntu ADB Client / Server
    participant D as Android adbd
    participant App as Android OS / Application
    Mac->>Shell: SSH 登入並執行命令
    Shell->>ADB: adb -s SERIAL shell ...
    ADB->>D: TCP 127.0.0.1:6520
    D->>App: 執行裝置操作
    App-->>D: 執行結果
    D-->>ADB: 回傳輸出
    ADB-->>Shell: 命令結果
    Shell-->>Mac: SSH 回傳結果
```

## 3. Android Emulator 與 Cuttlefish 比較

```mermaid
flowchart TB
    Mac["MacBook Pro · macOS"] --> HV["Hypervisor.framework"]
    HV --> AVD["Android Emulator / AVD"] --> E["Android"]
    Mac --> Fusion["VMware Fusion"] --> Ubuntu["Ubuntu / KVM"]
    Ubuntu --> CF["Cuttlefish"] --> C["Android"]
    Test["測試端"] -->|macOS ADB| E
    Test -->|SSH 至 Ubuntu 執行 ADB| C
```

| 層級 | Android Emulator | Cuttlefish（Home Lab cf-0.3） |
| --- | --- | --- |
| 實體主機 | MacBook Pro | MacBook Pro |
| 裝置執行環境 | macOS | VMware Fusion 內的 Ubuntu |
| 虛擬化 | Hypervisor.framework | VMware Fusion + KVM |
| 裝置提供者 | Android Emulator | Google Cuttlefish |
| 映像檔來源 | Android SDK Repository | Android CI |
| 裝置建立與啟動 | AVD Manager / Emulator | CVD |
| Guest OS | Android | Android AOSP |
| 裝置通訊 | ADB | ADB |

兩條路徑都能讓 Android Cookbook 與 Device Test Runner 沿用相同的 ADB 操作。以查詢 SDK 為例，在對應主機上執行 `adb -s "$SERIAL" shell getprop ro.build.version.sdk` 即可。

## 4. 三個專案的整合方向（規劃中）

以下是未來的責任分工。cf-0.3 已有 Cuttlefish 部署與就緒檢查，跨提供者的 Common Device Interface 仍在規劃中，進度見 [roadmap](../../roadmap.md)。

```mermaid
flowchart TD
    Runner["Device Test Runner<br/>Scenario / Retry / Timeout / Artifact / Recorder"]
    Cookbook["Android Cookbook<br/>ADB / Activity / Package / Performance / Test APK"]
    Runner -->|執行測試步驟| Cookbook
    subgraph Env["Android Environment · 裝置準備與生命週期管理"]
        Common["Common Device Interface<br/>Inventory / Selection / Readiness / Capabilities"]
        Common --> Emulator["Emulator<br/>macOS / Linux"]
        Common --> CF["Cuttlefish<br/>Linux / KVM"]
        Common --> Pixel["Physical<br/>Pixel / USB"]
        Emulator --> IO["ADB / Fastboot · 依裝置能力提供"]
        CF --> IO
        Pixel --> IO
    end
    Runner -->|選取裝置與等待就緒| Common
    Cookbook -->|對選定裝置執行操作| IO
```

Device Test Runner 負責安排測試情境、重試、逾時、錄製與結果收集。Android Environment 負責列出裝置、選取目標並回報就緒狀態與支援能力。Android Cookbook 使用選定裝置執行測試操作。需要 Fastboot 的情境應先確認裝置與提供者支援該操作。
