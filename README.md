# LineageOS 18.1 device tree - Samsung Galaxy A01 Core / M01 Core

Unofficial LineageOS 18.1 (Android 11) device tree for every Galaxy A01 Core and M01 Core model.

> **Status: the ROM has not been compiled or booted on any model yet.**
> Read [Before flashing](#before-flashing) first.

## Supported models

| Model | Name | Firmware checked with this tree |
|---|---|---|
| SM-A013F | Galaxy A01 Core | A013FPUU7AWA1 |
| SM-A013G | Galaxy A01 Core | A013GXXU4AVF4 |
| SM-A013M | Galaxy A01 Core (Latin America) | A013MUBS3AWC1 |
| SM-M013F | Galaxy M01 Core | M013FDDU7AWA1 |

"Checked" means on a PC: extraction, build configuration and SELinux policy. Nothing was run on
a phone.

One tree covers all of them. The model is chosen by the stock firmware you extract before
building: the stock partitions, partition sizes, model name and fingerprint come from it.

**A finished build only fits the model whose firmware was used.** Do not flash it on another one.

## Device specifications

| | Galaxy A01 Core / M01 Core |
|---|---|
| Codename | `a01core` |
| SoC | MediaTek MT6739 |
| CPU | Quad-core Arm Cortex-A53, running a 32-bit kernel and userspace |
| GPU | PowerVR GE8100 |
| RAM | 1 GB or 2 GB, depending on the variant |
| Storage | 16 GB or 32 GB, depending on the variant, microSD slot |
| Display | 5.3", 720 x 1480 |
| Rear camera | 8 MP, f/2.2, LED flash |
| Front camera | 5 MP, f/2.4 |
| Battery | 3000 mAh, Li-Ion |
| Dimensions | 141.7 x 67.5 x 8.6 mm, 150 g |
| Stock OS | Android 10 (Go edition) |
| Kernel | Linux 4.14.141 |
| Partitions | Dynamic (`super`), non-A/B, with a dedicated recovery partition |

## How this tree works

| Partition | Source |
|---|---|
| `boot` | Built, using `prebuilt/kernel` and `prebuilt/dtb` |
| `system`, `product` | Built (LineageOS, Android Go configuration) |
| `vendor`, `odm` | Stock images of your model, packed into `super.img` by the build |
| `vbmeta` | Stock image of your model with the AVB flags set to 3 (verification disabled) |
| `dtbo`, `recovery` and everything else | Not touched |

The stock Android 10 `vendor` is kept, so the system ships VNDK 29.

### Partition sizes

| Item | Bytes |
|---|---|
| `super` | 2365587456 |
| `main` group limit | 2361393152 |
| Stock `odm` | 4349952 |
| Stock `vendor` | 182202368 to 182317056 |
| Left for `system` + `product` | About 2174 MB |
| `boot` | 33554432 |

The layout is the same in the four firmwares above. The extractor reads it from the firmware, so
nothing has to be edited by hand.

### Files

| Path | Purpose |
|---|---|
| `BoardConfig.mk`, `device.mk`, `lineage_a01core.mk` | Board and product configuration |
| `Android.mk` | `pacote-odin` target, which creates the Odin package |
| `sepolicy/private` | Rules that used to live in Samsung's `system` |
| `rootdir/fstab.mt6739` | First stage mounts |
| `prebuilt/kernel`, `kernel/a013m.patch` | Kernel and the changes made to its source |
| `prebuilt/dtb` | Device tree blob, identical to the stock one of every model |
| `prebuilt/dtbo-ltn.img` | SM-A013M overlays. Reference only: not built, do not flash |
| `tools/extrair-firmware.py` | Extracts the stock files from the firmware |
| `tools/mkdtimg-samsung.py` | Creates dtb/dtbo images in Samsung's format |

## Building

Requirements: 64-bit Linux, about 300 GB of free disk space, 16 GB of RAM, `lz4`, and the
usual Android 11 build dependencies.

1. Get the source:

       repo init -u https://github.com/LineageOS/android.git -b lineage-18.1 --git-lfs
       repo sync -c --no-tags
       git clone https://github.com/zanfss0/android_device_samsung_a01core device/samsung/a01core

2. Extract the stock files. You need the complete Android 10 firmware **of your own model**,
   as the full ZIP or just the `AP_*.tar.md5` file:

       python3 device/samsung/a01core/tools/extrair-firmware.py FIRMWARE.zip

   The script checks the images against Samsung's own hashes and prints the model it found.
   The files go to `prebuilt/firmware/`. They belong to Samsung and are not part of this
   repository.

3. Build:

       source build/envsetup.sh
       lunch lineage_a01core-userdebug
       m pacote-odin

   To build for another model, run step 2 with its firmware and `m installclean` before
   building again.

Output, in `out/target/product/a01core/`:

- `lineage_a01core-<model>-odin.tar`: `boot.img`, `super.img` and the correct `vbmeta.img`, for the
  AP field in Odin.
- `super.img`: `system`, `vendor`, `product` and `odm` (`m superimage` builds only this).

## Before flashing

- The bootloader must be unlocked. This wipes the phone and permanently trips Knox.
- **Back up `sec_efs`, `efs`, `nvram`, `nvdata`, `nvcfg`, `protect1` and `protect2`** to a
  computer. They hold the IMEI and network calibration. Never share these files.
- Keep a complete stock firmware of your model at hand, with the same or a newer binary
  version than the one installed. Older ones are rejected.
- Extract the firmware version that is installed on the phone, or a newer one.
- **Do not flash the `vbmeta.img` generated by the build** or any empty vbmeta. One SM-A013M
  stopped booting (`OK_NOT_SIGNED`) with an empty one installed. The Odin package already
  contains the right file.
- Coming from the stock ROM, format data in recovery.

You do this at your own risk.

## SELinux

- The ROM is configured as **enforcing**. In `userdebug` builds only `su` and `backuptool` are
  permissive, which is the LineageOS default.
- The LineageOS policy was compiled on a PC together with the stock vendor policy of each
  firmware listed above, using the same options as `init`, without errors.
- `TARGET_HAS_FUSEBLK_SEPOLICY_ON_VENDOR := true` is mandatory. Without it both policies
  conflict and the phone cannot boot, not even in permissive mode.
- To check on the device: `adb shell getenforce` and `adb shell dmesg | grep avc`.

## Kernel

Built from https://github.com/almondnguyen/android_kernel_samsung_a01core (commit `108ef42fe`)
with `kernel/a013m.patch` applied, `a01core_defconfig` and Android's GCC 4.9.

The public source forces SELinux to permissive. The patch removes that, restores dm-verity and
selects the Latin America overlays. The kernel used by the public TWRP builds is always
permissive, so it cannot replace this one.

## Related

- OrangeFox recovery: https://github.com/zanfss0/android_device_samsung_a01core-recovery

## Credits

- LineageOS and the Android Open Source Project
- almondnguyen: kernel source and the
  [a01core TWRP tree](https://github.com/almondnguyen/twrp_device_samsung_a01core)
- Everyone who helped with testing

## Licenses

Files in this tree: Apache-2.0. `prebuilt/kernel` and `kernel/a013m.patch`: GPL-2.0.
