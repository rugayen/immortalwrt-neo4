#!/usr/bin/env python3
"""
以官方 ImmortalWrt 25.12.2 rockchip/armv8 的 config.buildinfo 为底，
生成自编译固件的 .config —— 目标是让内核 vermagic 与官方 kmods 目录一致，
从而可以直接从官方源安装内核模块。

原理：
  内核 .vermagic = md5(sort(grep '=[ym]' .config.set))
  .config.set 由三部分决定：
    1) target 的内核默认配置（.config.target）—— 源码自带，我们与官方同 tag，一致
    2) CONFIG_KERNEL_* 覆盖 —— 来自 .config，在官方 buildinfo 里
    3) 各包声明的 Kernel-Config override —— 来自 feeds 包，必须与官方 feeds.buildinfo 一致
  所以：官方 buildinfo（顶层配置）+ 官方 feeds.buildinfo（包集合）=> 官方 vermagic。

本脚本做的事：
  - 保留官方 buildinfo 全部内容（含 CONFIG_KERNEL_* / ALL_KMODS / BUILDBOT 等）
  - 删除其它设备的 CONFIG_TARGET_DEVICE_* / CONFIG_TARGET_DEVICE_PACKAGES_* 行
  - 加入 NEO4 设备行
  - 追加本项目额外的包选择与 rootfs 大小
  - 删除 CONFIG_TARGET_MULTI_PROFILE（单设备构建），保留 PER_DEVICE_ROOTFS

用法：python3 make-neo4-config.py <官方config.buildinfo> <输出.config>
"""
import sys
import re

# 本项目额外需要的包（都不是 kmod-*，不影响内核 .config.set）
EXTRA_PACKAGES = [
    "luci",
    "luci-ssl",
    "luci-i18n-base-zh-cn",   # LuCI 简体中文
    "odhcp6c",                # IPv6 DHCPv6 客户端
    "parted",                 # eMMC 剩余空间分区
    "e2fsprogs",              # mkfs.ext4
    "block-mount",            # 按 fstab 挂载
    "cypress-firmware-43430-sdio",  # AP6212/BCM43430 SDIO 固件
    "wpad-openssl",
    "iw",
    "u-boot-nanopi-neo4-rk3399",     # NEO4 的 U-Boot（pine64-bin 需要其 -uboot.img）
    "trusted-firmware-a-rk3399",     # rkbin：idbloader/trust
]

NEO4_DEVICE = "friendlyarm_nanopi-neo4"
ROOTFS_PARTSIZE = 4096  # 4GB 软件包空间


def main():
    if len(sys.argv) != 3:
        print("usage: make-neo4-config.py <official-config.buildinfo> <out.config>")
        return 2
    src, dst = sys.argv[1], sys.argv[2]

    with open(src, encoding="utf-8") as f:
        lines = f.read().splitlines()

    out = []
    removed_devices = 0
    for line in lines:
        # 删除其它设备的行（保留 TARGET_rockchip / TARGET_rockchip_armv8 等架构级项）
        if re.match(r"^CONFIG_TARGET_DEVICE_", line) or \
           re.match(r"^CONFIG_TARGET_DEVICE_PACKAGES_", line):
            removed_devices += 1
            continue
        # 单设备构建：去掉 MULTI_PROFILE / ALL_PROFILES（它们等价于多设备构建）
        if line.startswith("CONFIG_TARGET_MULTI_PROFILE=") or \
           line.startswith("CONFIG_TARGET_ALL_PROFILES="):
            continue
        # rootfs 大小由本项目决定（4GB），替换官方默认值而非追加
        if line.startswith("CONFIG_TARGET_ROOTFS_PARTSIZE="):
            continue
        out.append(line)

    # 追加本项目配置
    out.append("")
    out.append("# ==== NeoPi NEO4 项目定制（由 make-neo4-config.py 追加） ====")
    out.append("# 设备：官方 25.12.2 无 NEO4 profile，使用本仓库移植的设备定义。")
    out.append("CONFIG_TARGET_rockchip_armv8_DEVICE_%s=y" % NEO4_DEVICE)
    out.append("CONFIG_TARGET_DEVICE_PACKAGES_rockchip_armv8_DEVICE_%s=\"\"" % NEO4_DEVICE)
    out.append("")
    out.append("# 软件包空间 4GB：squashfs 之外由 fstools 作 overlay。")
    out.append("CONFIG_TARGET_ROOTFS_PARTSIZE=%d" % ROOTFS_PARTSIZE)
    out.append("")
    out.append("# 额外包（均为非 kmod-*，不改变内核 .config.set）。")
    for p in EXTRA_PACKAGES:
        out.append("CONFIG_PACKAGE_%s=y" % p)

    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")

    print("已生成 %s" % dst)
    print("  移除官方设备行: %d" % removed_devices)
    print("  保留行数: %d" % len(out))
    print("  目标设备: %s" % NEO4_DEVICE)
    print("  rootfs 大小: %d MB" % ROOTFS_PARTSIZE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
