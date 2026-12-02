# NanoPi NEO4 · ImmortalWrt 固件构建套件

为 **FriendlyARM NanoPi NEO4**（Rockchip RK3399，1GB RAM，自行加装 32GB eMMC）构建
**ImmortalWrt v25.12.2** 完整可启动固件的构建套件。

> ⚠️ **为什么需要自己编译**
> 截至 ImmortalWrt 25.12.2，官方 `rockchip/armv8` 目标里**没有 NanoPi NEO4 的设备定义**，
> 官网固件选择器对 NEO4 返回 “No model found”，也没有预编译镜像；OpenWrt 主线同样未合入。
> 本套件把 NEO4 的设备定义与 U-Boot 配置**移植**进官方源码后再编译 ——
> 这是一个社区移植版，不是官方签名构建。

---

## 目录

- [1. 硬件要点](#1-硬件要点)
- [2. 固件特性](#2-固件特性)
- [3. 产物](#3-产物)
- [4. 构建方式](#4-构建方式)
- [5. 刷写固件](#5-刷写固件)
- [6. 首次启动](#6-首次启动)
- [7. 官方 kmod 源（重要）](#7-官方-kmod-源重要)
- [8. 实现要点](#8-实现要点)
- [9. 已知限制](#9-已知限制)
- [10. 文件清单](#10-文件清单)

---

## 1. 硬件要点

来自 FriendlyELEC 官方 Wiki：

| 项目 | 说明 |
| --- | --- |
| SoC | Rockchip RK3399（双核 A72 + 四核 A53） |
| 内存 | 1GB DDR3-1866（**偏紧**，够跑轻量路由） |
| 存储 | 原厂无板载 eMMC，本套件面向**自行加装 32GB eMMC** 的机器 → 支持 SD 卡 / eMMC 启动 |
| 网络 | 1 × 原生千兆以太网（RK3399 GMAC，驱动已内置） |
| 无线 | 板载 AP6212（BCM43430，**仅 2.4G** SDIO Wi-Fi/BT） |
| 接口 | 1×USB3.0、2×USB2.0、HDMI、MIPI-CSI、40pin GPIO、RTC |
| 供电 | 5V/3A，Type-C 或 40pin 第 2/4 脚 |

> 固件是一张**完整磁盘镜像**（含 U-Boot + idbloader/trust + 内核 + 根文件系统），
> 无论刷 SD 卡还是 eMMC，写入方式一致。

---

## 2. 固件特性

构建产物已内置以下配置，**刷完即达最终状态**，无需手工进 LuCI 调整：

| 项目 | 配置 |
| --- | --- |
| 系统 | ImmortalWrt **v25.12.2**（固定发布 tag，非 master 快照） |
| 分区表 | **GPT**（构建期由 `neo4-gpt-convert.py` 从 MBR 转换并逐项校验） |
| 软件包空间 | root 分区 **4GB**（squashfs 之外由 fstools 作 overlay） |
| 扩展存储 | 首次启动自动把启动盘剩余空间建成第 3 分区（ext4）挂载到 **`/opt`** |
| LAN | **DHCP 客户端**（从上游获取地址；自身 DHCP 服务器已关闭） |
| IPv6 | 保留 RA（`accept_ra=2`）+ DHCPv6 客户端， lan6 接口随之建立 |
| 无线 | AP 模式，SSID `ImmortalWrt`，2.4G（HT20 / CN），已带 brcmfmac + BCM43430 固件与 NVRAM 软链 |
| LuCI | **简体中文** 界面 |
| 主机名 | `NEO4` |
| 内核模块 | **可直接安装官方源的内核模块**，见 [第 7 节](#7-官方-kmod-源重要) |

---

## 3. 产物

### 预编译固件（Releases）

已编译好的固件发布在 GitHub Releases，无需自建即可下载：

**https://github.com/rugayen/immortalwrt-neo4/releases/tag/v25.12.2**

| 资产 | 用途 |
| --- | --- |
| `immortalwrt-neo4-squashfs-eflasher.img.gz` | **推荐**：eFlasher 烧写 SD 卡 / eMMC（纯 gzip） |
| `immortalwrt-neo4-ext4-eflasher.img.gz` | 同上，ext4 根文件系统 |
| `*-squashfs-sysupgrade.img.gz` | 原生包，用于 balenaEtcher / dd 直接写卡 |
| `*-ext4-sysupgrade.img.gz` | 原生包，ext4 根文件系统 |
| `*.manifest` | 固件内包版本清单 |
| `*.bom.cdx.json` | CycloneDX SBOM 供应链清单 |
| `SHA256SUMS` | 校验和（`sha256sum -c SHA256SUMS`） |

> 烧写步骤见 [第 5 节](#5-刷写固件)。eFlasher 包是重新压制的纯 gzip，
> 部分 eFlasher 版本不接受原生包的尾部 JSON 元数据，故整盘刷写请用 eFlasher 包。

### 自行构建

构建成功后产出（文件名带版本号）：

```
bin/targets/rockchip/armv8/
├── immortalwrt-25.12.2-rockchip-armv8-friendlyarm_nanopi-neo4-squashfs-sysupgrade.img.gz
├── immortalwrt-25.12.2-rockchip-armv8-friendlyarm_nanopi-neo4-ext4-sysupgrade.img.gz
├── immortalwrt-25.12.2-rockchip-armv8-friendlyarm_nanopi-neo4.manifest
└── immortalwrt-25.12.2-rockchip-armv8-friendlyarm_nanopi-neo4.bom.cdx.json
```

- 这是**已包含 U-Boot 的完整可启动镜像**（RK3399 的 `BOOT_FLOW := pine64-bin`
  会把 idbloader / u-boot / trust 直接打进镜像），直接写入 SD 卡或 eMMC 即可首次启动。
- 文件名里的 `sysupgrade` 是 OpenWrt/ImmortalWrt 的命名习惯；对 rockchip 而言它就是卡刷镜像。

**整盘刷写请用 eFlasher 专用包**（由 `make-eflasher-packages.py` 生成）：

```
immortalwrt-neo4-squashfs-eflasher.img.gz    ← 推荐
immortalwrt-neo4-ext4-eflasher.img.gz
```

> OpenWrt 的 `*-sysupgrade.img.gz` 是「gzip 数据流 + 尾部 JSON 元数据」格式，
> 部分 eFlasher 的解压实现不接受尾部数据（`gzip -t` 报 trailing garbage）。
> eFlasher 包是**重新压制的纯 gzip（尾部 0 字节）**，任意 eFlasher 版本都能正常解开。
> 转换全程流式处理，内存占用恒定在几 MB（4GB root 分区镜像解压后约 4.1GB）。

---

## 4. 构建方式

### A. 本机 / WSL2 / Ubuntu 原生编译

要求：Ubuntu 22.04+ 或 Debian 12+，x86_64，≥4 核，**≥40GB 空闲磁盘**，可访问 github.com。

```bash
sudo apt-get update
sudo apt-get install -y build-essential clang flex bison g++ gawk gcc-multilib \
  g++-multilib gettext git libncurses5-dev libssl-dev python3 python3-distutils \
  python3-setuptools python3-pyelftools rsync unzip zlib1g-dev file wget ccache \
  gdisk libelf-dev libdw-dev

cd immortalwrt-neo4
chmod +x build-immortalwrt-neo4.sh
./build-immortalwrt-neo4.sh
```

> `libelf-dev` / `libdw-dev` 是必需的：官方 `config.buildinfo` 带 `CONFIG_DEVEL=y`，
> 会选中 `kselftests-bpf` 等 devel 包，缺 `libelf.h` 会在编译阶段中断。

常用环境变量：

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `IMMORTALWRT_BRANCH` | `v25.12.2` | 源码 tag/分支。**改这个会导致 vermagic 变化**，官方 kmod 随即装不上 |
| `IMMORTALWRT_REPO` | 官方 immortalwrt | 源码仓库 |
| `WORKDIR` | `./immortalwrt` | 源码工作目录 |
| `JOBS` | `nproc` | 编译并行度 |

> **首次编译约 4~6 小时**，磁盘占用可达 30GB+（官方 buildinfo 会选中全部 kmod 与 devel 包）。

### B. Docker（不想污染本机环境）

```bash
cd immortalwrt-neo4
docker build -t neo4-builder .
docker run --rm -it -v "$PWD":/work -w /work neo4-builder \
  ./build-immortalwrt-neo4.sh native
```

### C. GitHub Actions（云端构建，无需本地 Linux）

1. 把本目录推到你自己的 GitHub 仓库；
2. **Actions → “Build ImmortalWrt for NanoPi NEO4” → Run workflow**（手动触发；
   主构建不绑定 push，避免每次提交 main 都触发一次 5 小时的全量编译）；
3. 跑完后在 **Artifacts** 下载 `immortalwrt-neo4` 压缩包；
4. 本套件的闭环脚本会在构建成功后自动生成 eFlasher 包。

工作流步骤依次为：

```
对齐官方 feeds → 移植 NEO4 设备/U-Boot → 注入运维手册配置
→ 官方 buildinfo 为底生成 .config → 编译 → 校验 vermagic → GPT 转换 → 上传产物
```

> **内存/磁盘提示**：GitHub 托管 runner 仅 ~7GB 内存 / ~14GB 磁盘。
> 本工作流已内置「释放磁盘空间」步骤并把并行度降到 `-j2` 以适配托管环境，
> 完整编译仍可能因资源不足失败 —— 失败时改用**自托管 runner**（建议 16GB+ 内存、40GB+ 磁盘）。

### D. 内核配置诊断（可选，用于排查 vermagic 不匹配）

`.github/workflows/verify-official-vermagic.yml` 与 `diagnose-vermagic.yml` 是轻量诊断工作流，
只编译内核（`make target/linux/compile`），几分钟内即可算出 `.config.set` 的 md5 并与官方
kmods 目录 hash 比对。修改内核相关配置后建议先跑这两个，避免白等数小时完整编译。

---

## 5. 刷写固件

### 方式一：eFlasher（推荐，整盘写入 eMMC）

FriendlyARM 官方烧写工具，Windows/macOS/Linux 均有：

1. 下载 [eFlasher](https://friendlyelec.com/) 并安装；
2. 把 `immortalwrt-neo4-squashfs-eflasher.img.gz` 放入 eFlasher 目录；
3. 编辑 eFlasher 目录下的 `eflasher.conf`，写入要烧写的镜像文件名，例如：

   ```ini
   autoStart=immortalwrt-neo4-squashfs-eflasher.img.gz
   ```

   > `eflasher.conf` 由 eFlasher 自带，本套件不生成；首次使用请按 eFlasher 的格式手写一行。

4. 插上 TF 卡 → 运行 eFlasher → 选择「固件烧写至 SD 卡」→ 开始；
5. 写入约 4.1GB，视读卡器速度约需 5~15 分钟，**中途不要拔卡**；
6. 完成后拔卡上电，NEO4 即从 SD 卡启动。

> 本套件交付时会把包改名为 `immortalwrt-neo4-squashfs-eflasher-ops-handbook.img.gz`
> 以示区分，eFlasher 配置里的文件名需与之对应。

### 方式二：直接写卡（Windows / Linux / macOS）

解压得到 `.img`（约 4.1GB）后写入 SD 卡：

- Windows：[balenaEtcher](https://www.balena.io/etcher/) 或 Rufus；
- Linux/macOS：

  ```bash
  gzip -dc xxx-eflasher.img.gz | sudo dd of=/dev/sdX bs=4M status=progress conv=fsync
  ```

  `/dev/sdX` 换成读卡器设备，**务必确认别写错盘**。

### 方式三：先 SD 启动再写 eMMC（无须额外硬件）

在已从 SD 卡启动的 NEO4 上执行：

```bash
gzip -dc immortalwrt-neo4-squashfs-eflasher.img.gz \
  | dd of=/dev/mmcblk1 bs=4M conv=fsync
```

`/dev/mmcblk1` 即 eMMC 设备（写完**拔掉 SD 卡**再重启，即从 eMMC 启动）。

> 启动优先级：检测到 SD 卡时优先从 SD 启动，否则从 eMMC 启动。
> 两块都刷了镜像时，拔掉 SD 才会走 eMMC。

---

## 6. 首次启动

1. 网线接 NEO4 **千兆网口** ↔ 上游路由器/交换机；
2. 等待约 1 分钟，NEO4 从上游获取地址（DHCP 客户端），主机名 `NEO4`；
3. 浏览器打开该地址 → LuCI（**简体中文**）；
4. **System → Administration** 设置 root 密码（ImmortalWrt 默认无密码）；
5. 确认 `/opt` 已挂载（剩余空间扩展）：

   ```bash
   df -h /opt
   ```

6. 无线默认开（SSID `ImmortalWrt`，密码 `00000000`），**请尽快修改**。

> NEO4 只有 1 个网口且被用作 LAN，需要更多网口时用 USB 网卡或 VLAN 扩展。
> 若 Wi-Fi 不认 NVRAM，固件已内置板级/通用 NVRAM 软链；仍异常时在
> **系统 → 软件** 安装 `brcmfmac-nvram-43430-sdio` 并重启。

---

## 7. 官方 kmod 源（重要）

本固件的**内核指纹与官方 v25.12.2 rockchip/armv8 完全一致**：

```
kernel - 6.12.103~9695dbb0de913313770c73e57b594a48-r1
```

官方内核模块按 vermagic 分目录发布，kmod 包对 `kernel (= ...)` 有精确依赖。
因为指纹一致，固件内置的官方 kmods 源可被 apk 正常解析，**直接装官方模块即可**：

```bash
apk update
apk add kmod-usb-net-rtl8152      # 举例：任意官方 kmod
```

源地址（已内置在 `/etc/apk/repositories.d/distfeeds.list` 首位）：

```
https://downloads.immortalwrt.org/releases/25.12.2/targets/rockchip/armv8/kmods/6.12.103-1-9695dbb0de913313770c73e57b594a48/packages.adb
```

### 如何做到指纹一致

内核 `vermagic = md5(sort(grep '=[ym]' .config.set))`，而 `.config.set` 由三部分合成：

1. target 的内核默认配置（同一 tag 源码天然一致）；
2. `CONFIG_KERNEL_*` 覆盖项；
3. **各 feed 包声明的 Kernel-Config override**。

所以做法不是手猜内核选项，而是**直接采用官方发布的构建配置**：

- `feeds.buildinfo` 覆盖 `feeds.conf.default`，再 `feeds install -a`
  —— feed commit 必须与官方 release 一致，缺一个 feed 就会少若干 override 行；
- `config.buildinfo` 原样作为 `.config` 底，只把 Target Profile 换成 NEO4，
  不改任何内核选项、不增删 `kmod-*` 模块（`make-neo4-config.py` 负责这个变换）。

> ⚠️ **改了内核相关配置就会失配**。构建流程内置 vermagic 强校验：
> 与官方 hash 不一致即构建失败，不会产出装不上官方 kmod 的固件。

---

## 8. 实现要点

### 8.1 移植（`apply_patches()`）

1. **`target/linux/rockchip/image/armv8.mk`** 追加设备（不写 `DEVICE_DTS`/`UBOOT_DEVICE_NAME`，
   由 rockchip 的 `Device/Default` 自动推导为 `DEVICE_DTS = rk3399-nanopi-neo4`、
   `UBOOT_DEVICE_NAME = nanopi-neo4-rk3399`）：

   ```makefile
   define Device/friendlyarm_nanopi-neo4
     $(Device/rk3399)
     DEVICE_VENDOR := FriendlyARM
     DEVICE_MODEL := NanoPi NEO4
     BOOT_FLOW := pine64-bin
     DEVICE_PACKAGES := kmod-brcmfmac brcmfmac-firmware-43430-sdio brcmfmac-nvram-43430-sdio
   endef
   TARGET_DEVICES += friendlyarm_nanopi-neo4
   ```

2. **`package/boot/uboot-rockchip/Makefile`** 把 `nanopi-neo4-rk3399` 加进 `UBOOT_TARGETS`
   并追加 U-Boot 块，使其使用主线 `nanopi-neo4-rk3399_defconfig` 编译出
   `nanopi-neo4-rk3399-uboot.img`。

其余（内核 DTS、ATF、idbloader/trust）由 ImmortalWrt 既有 RK3399 构建链提供，
与 NanoPC-T4 / NanoPi-R4S 同源。

### 8.2 配置文件生成（`make-neo4-config.py`）

以官方 `config.buildinfo` 为底做三件事，**不触碰任何内核选项**：

1. 删除 63 个其它设备的 `CONFIG_TARGET_DEVICE_*` 行，收敛为单设备构建；
2. 去掉 `CONFIG_TARGET_MULTI_PROFILE` / `CONFIG_TARGET_ALL_PROFILES`，root 分区改为 4096MB；
3. 追加 NEO4 设备行与本项目的包选择（全部为**非 `kmod-*`**，故不改变 `.config.set`）。

### 8.3 运行时配置（`files/` 目录）

| 文件 | 作用 |
| --- | --- |
| `etc/config/network` | LAN 为 DHCP 客户端；lan6 为 DHCPv6；桥接 br-lan |
| `etc/config/dhcp` | 关闭自身 DHCP 服务器（`ignore 1`），DNS 转发参数 |
| `etc/config/firewall` | lan 区 input/output/forward 全放行（含 lan6），开启 flow offloading |
| `etc/config/wireless` | 2.4G AP，SSID/加密/信道 |
| `etc/sysctl.d/99-neo4-ipv6.conf` | `accept_ra=2`，保留上游 RA |
| `etc/uci-defaults/99-neo4-firstboot` | 主机名 `NEO4`、LuCI 语言 `zh_cn`（带守卫，失败下次启动重试） |
| `etc/uci-defaults/99-neo4-emmc-opt` | 把启动盘剩余空间建成 p3、格式化 ext4、挂载 `/opt` 并写 `rc.local` |
| `etc/uci-defaults/99-neo4-wireless-firmware` | 补 AP6212/BCM43430 的板级与通用 NVRAM 软链 |
| `etc/rc.local` | 开机挂载 `/opt`（手册实测本固件 fstab 不可用，故走 rc.local） |
| `etc/apk/repositories.d/distfeeds.list` | apk 源，含官方 kmods 源（首位） |

> 所有 uci-defaults 脚本均为**幂等 + 失败安全**：出错只记日志、不阻断启动，
> 返回非 0 时 uci-defaults 会保留脚本，下次启动自动重试。

---

## 9. 已知限制

- **1GB 内存偏紧**：够跑基础路由 + LuCI，不建议再装 Docker 或大量插件。
- **非官方移植**：未经 ImmortalWrt 官方硬件验证。建议先刷 SD 卡验证启动、网口/USB/Wi-Fi 正常后再写 eMMC。
- **Wi-Fi 仅为 2.4G**：板载 AP6212 性能一般，主打有线路由时建议把无线当备用。
- **换 tag 会失去官方 kmod**：改 `IMMORTALWRT_BRANCH` 后 vermagic 变化，
  官方 kmod 将装不上（构建会因 vermagic 校验失败而中止）。
- **默认凭据需修改**：无线密码 `00000000`，root 初始无密码。
- **首次启动会重建分区表**：扩展 `/opt` 会在启动盘上创建第 3 分区并格式化，
  仅作用于新建分区，不覆盖已有数据；但请勿在重要数据盘上直接使用。

---

## 10. 文件清单

| 文件 | 作用 |
| --- | --- |
| `build-immortalwrt-neo4.sh` | 一键克隆 + 对齐 feeds + 移植 + 配置 + 编译 + GPT 转换 |
| `make-neo4-config.py` | 官方 `config.buildinfo` → NEO4 单设备 `.config`（CI 与本地同源） |
| `make-eflasher-packages.py` | sysupgrade 镜像 → eFlasher 纯 gzip 包（流式，内存恒定） |
| `neo4-gpt-convert.py` | MBR → GPT 转换与逐项校验 |
| `files/` | 注入固件的运行时配置（网络/DHCP/无线/防火墙/uci-defaults/apk 源） |
| `Dockerfile` | 编译环境镜像（仅装依赖） |
| `.github/workflows/build-neo4.yml` | 云端构建主工作流 |
| `.github/workflows/verify-official-vermagic.yml` | 轻量诊断：算 vermagic 并与官方比对 |
| `.github/workflows/diagnose-vermagic.yml` | 轻量诊断：对比 `.config.set` 差异 |
| `build-report.md` | 历史构建记录与问题分析 |
