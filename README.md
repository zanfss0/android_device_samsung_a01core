# LineageOS 18.1 device tree - Samsung Galaxy A01 Core / M01 Core

Unofficial LineageOS 18.1 (Android 11) device tree for every Galaxy A01 Core and M01 Core model.

> **Status: beta. Most features work on a SM-A013M. Calls, SMS and 4G data have not been tested yet.**
> See [Test results](#test-results).
> Read [Before flashing](#before-flashing) first.

## Download

- ROM: https://sourceforge.net/projects/los-18-1-unofficial--a01-core/
- XDA thread: https://xdaforums.com/t/rom-11-unofficial-beta-lineageos-18-1-for-galaxy-a01-core-m01-core-a01core.4816221/

## Supported models

| Model | Name | Firmware checked with this tree |
|---|---|---|
| SM-A013F | Galaxy A01 Core | A013FPUU7AWA1 |
| SM-A013G | Galaxy A01 Core | A013GXXU4AVF4 |
| SM-A013M | Galaxy A01 Core (Latin America) | A013MUBS3AWC1 |
| SM-M013F | Galaxy M01 Core | M013FDDU7AWA1 |

"Checked" means on a PC: build configuration, SELinux policy and model detection. Not every model
has been tested on a phone.

**One build works on all of them.** The installation ZIP only replaces `system`, `product` and
`boot`. The stock `vendor` and `odm` stay on the phone, and the ROM reads the model from them
while booting, so a SM-A013F shows up as SM-A013F and a SM-M013F as SM-M013F.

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
| `vendor`, `odm` | Not touched: the ones already on the phone are used |
| `vbmeta`, `dtbo`, `recovery` and everything else | Not touched |

The stock Android 10 `vendor` is kept, so the system ships VNDK 29.

### Partition sizes

| Item | Bytes |
|---|---|
| `super` | 2365587456 |
| `main` group limit | 2361393152 |
| Reserved for the stock `vendor` and `odm` | 201326592 |
| Limit for `system` + `product` | 2160066560 |
| `boot`, `recovery` | 33554432 |

The layout is the same in the four firmwares above.

### Files

| Path | Purpose |
|---|---|
| `BoardConfig.mk`, `device.mk`, `lineage_a01core.mk` | Board and product configuration |
| `system.prop` | Uses the model stored in the stock `odm` and `vendor`, enables the navigation bar |
| `overlay` | Wi-Fi hotspot interface names |
| `Android.mk` | Optional `odin-package` target |
| `sepolicy/private` | Rules that used to live in Samsung's `system` |
| `rootdir/fstab.mt6739` | First stage mounts |
| `rootdir/recovery.fstab` | Partitions used to create the installation ZIP |
| `prebuilt/kernel`, `kernel/*.patch` | Kernel and the changes made to its source |
| `prebuilt/dtb` | Device tree blob, identical to the stock one of every model |
| `prebuilt/dtbo-ltn.img` | SM-A013M overlays. Reference only: not built, do not flash |
| `tools/extract-firmware.py` | Creates the vbmeta for your model from its stock firmware |
| `tools/mkdtimg-samsung.py` | Creates dtb/dtbo images in Samsung's format |

## Building

Requirements: 64-bit Linux, about 300 GB of free disk space, 16 GB of RAM, and the usual
Android 11 build dependencies. No stock firmware is needed.

1. Get the source:

       repo init -u https://github.com/LineageOS/android.git -b lineage-18.1 --git-lfs
       repo sync -c --no-tags
       git clone https://github.com/zanfss0/android_device_samsung_a01core device/samsung/a01core

2. Build:

       source build/envsetup.sh
       lunch lineage_a01core-userdebug
       m bacon

The result is `out/target/product/a01core/lineage-18.1-*-a01core.zip`, for every model.
Do not flash the `recovery.img`, `vbmeta.img` or `super_empty.img` found in the same folder.

### Optional: Odin package

An Odin package contains `super.img`, which includes `vendor` and `odm`. For that reason it
**only fits one model**. Extract the firmware of that model and build with `A01CORE_ODIN=true`:

       python3 device/samsung/a01core/tools/extract-firmware.py FIRMWARE.zip
       export A01CORE_ODIN=true
       m installclean && m odin-package

The result is `lineage_a01core-<model>-odin.tar`. Run `unset A01CORE_ODIN` and
`m installclean` before building the ZIP again.

## Before flashing

- The bootloader must be unlocked. This wipes the phone and permanently trips Knox.
- **Back up `sec_efs`, `efs`, `nvram`, `nvdata`, `nvcfg`, `protect1` and `protect2`** to a
  computer. They hold the IMEI and network calibration. Never share these files.
- Keep a complete stock firmware of your model at hand, with the same or a newer binary
  version than the one installed. Older ones are rejected.
- **Do not flash the `vbmeta.img` generated by the build** or any empty vbmeta. One SM-A013M
  stopped booting (`OK_NOT_SIGNED`) with an empty one installed.

## Installing

1. Install the stock Android 10 firmware of your model, if it is not installed already.
2. Create the vbmeta for your model. `FIRMWARE.zip` must be the version installed on the phone,
   and `lz4` must be installed on the computer:

       python3 tools/extract-firmware.py FIRMWARE.zip

3. In Odin, flash `prebuilt/firmware/vbmeta-<model>.tar` in the AP field, together with or before
   a custom recovery (TWRP or OrangeFox).
4. In the recovery, format data, reboot to recovery and install the ROM ZIP.
5. Install the DM Verity Force Encryption ZIP. **It is required.** With forced encryption
   disabled, your data may be stored unencrypted.
6. Google apps are optional and not included. Use a small package for **Android 11, `arm`** and
   install it before the first boot. MindTheGapps `arm` was tested and works on a SM-A013M.
   `arm64` packages (NikGapps, MindTheGapps) were tested and do not work: the system is 32-bit
   (`armeabi-v7a`). Heavy packages may cause lag and freezes. Builds made before 1 January 2027
   have no free space for them.

You do this at your own risk.

## Test results

Tested by onlyosoreta_ on a SM-A013M (baseband A013MUBU3AUH2). The other models have not been reported yet.
Last report: 1 January 2027.

| Result | Features |
|---|---|
| Working | Power on/off, battery level, offline charging, sleep and wake, stability, alarm, touch, brightness, rotation, buttons, SIM and signal, Wi-Fi, Bluetooth, USB charging, speaker, earpiece, headphone jack, rear and front cameras, video recording, flashlight, vibration, SD card, microphone, screenshots, screen recorder, installing Google apps |
| Partial | USB OTG (details not known yet) |
| Not working | MTP (copying files to a computer over USB) |
| Not tested | Calls, call audio and speakerphone, SMS, 4G data, hotspot, GPS, proximity sensor, banking apps, video streaming |
| Notes | Moderate heating reported |

Fixed after the first test (31 December 2026):

- Wi-Fi and Bluetooth: `prebuilt/kernel` was missing their drivers. The GPS driver was missing too.
- Headphone jack: Android was waiting for events this kernel does not send.
- Offline charging: the charging screen service did not exist.
- Cameras and video recording: they started working in the same build. The exact cause was not
  identified.

## Known limitations

- No VoLTE or VoWiFi: MediaTek's IMS service was part of the stock `system`. Calls use 2G/3G, so
  they will not work on networks without them.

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
with `kernel/a013m.patch` and `kernel/connectivity.patch` applied, `a01core_defconfig` and Android's GCC 4.9.

The public source forces SELinux to permissive. The patch removes that, restores dm-verity and
selects the Latin America overlays. The kernel used by the public TWRP builds is always
permissive, so it cannot replace this one.

The public source also leaves the Wi-Fi, Bluetooth and GPS drivers out of the build.
`connectivity.patch` builds them into the kernel, as in the stock one. The GPS driver is missing
from that source and comes from Motorola's
[MediaTek GPS module](https://github.com/MotorolaMobilityLLC/vendor-mediatek-kernel_modules-connectivity-gps)
(branch `android-10-release-qof`).

## Related

- OrangeFox recovery: https://github.com/zanfss0/android_device_samsung_a01core-recovery

## Credits

- LineageOS and the Android Open Source Project
- almondnguyen: kernel source and the
  [a01core TWRP tree](https://github.com/almondnguyen/twrp_device_samsung_a01core)
- onlyosoreta_: testing on a real SM-A013M

## Licenses

Files in this tree: Apache-2.0. `prebuilt/kernel` and `kernel/*.patch`: GPL-2.0.
