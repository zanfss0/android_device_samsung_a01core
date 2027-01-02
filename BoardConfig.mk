#
# SPDX-License-Identifier: Apache-2.0
#

DEVICE_PATH := device/samsung/a01core

# Architecture: 64-bit CPU, but the stock kernel and userspace are 32-bit
TARGET_ARCH := arm
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := armeabi-v7a
TARGET_CPU_ABI2 := armeabi
TARGET_CPU_VARIANT := cortex-a53
TARGET_USES_64_BIT_BINDER := true

# Platform
TARGET_BOARD_PLATFORM := mt6739
TARGET_BOOTLOADER_BOARD_NAME := k39tv1_bsp_1g_titan
TARGET_NO_BOOTLOADER := true
TARGET_SCREEN_DENSITY := 320

# go_defaults.mk already sets this variable, so system.prop is not picked up automatically
TARGET_SYSTEM_PROP += $(DEVICE_PATH)/system.prop

# Kernel (built from source)
TARGET_PREBUILT_KERNEL := $(DEVICE_PATH)/prebuilt/kernel
BOARD_KERNEL_IMAGE_NAME := zImage
BOARD_KERNEL_CMDLINE := bootopt=64S3,32S1,32S1
BOARD_KERNEL_BASE := 0x40000000
BOARD_KERNEL_PAGESIZE := 2048
BOARD_BOOTIMG_HEADER_VERSION := 2
BOARD_INCLUDE_DTB_IN_BOOTIMG := true
BOARD_PREBUILT_DTBIMAGE_DIR := $(DEVICE_PATH)/prebuilt/dtb
BOARD_MKBOOTIMG_ARGS := \
    --board SRPTE06B004 \
    --header_version $(BOARD_BOOTIMG_HEADER_VERSION) \
    --kernel_offset 0x00008000 \
    --ramdisk_offset 0x05000000 \
    --tags_offset 0x04000000 \
    --dtb_offset 0x04000000

# SELinux: enforcing. Do not add androidboot.selinux=permissive here.
# Requires the prebuilt/kernel of this tree: the one in the public TWRP is always permissive.
TARGET_USES_PREBUILT_VENDOR_SEPOLICY := true
# Samsung's vendor already labels fuseblk; a duplicate stops init from loading the policy
TARGET_HAS_FUSEBLK_SEPOLICY_ON_VENDOR := true
BOARD_PLAT_PRIVATE_SEPOLICY_DIR += $(DEVICE_PATH)/sepolicy/private

# dtbo is intentionally NOT built: the stock one of each model is already correct.

# Partitions
BOARD_FLASH_BLOCK_SIZE := 131072
BOARD_BOOTIMAGE_PARTITION_SIZE := 33554432
BOARD_CACHEIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_CACHEIMAGE_PARTITION_SIZE := 131072000
BOARD_USES_METADATA_PARTITION := true
TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true
BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_PRODUCTIMAGE_FILE_SYSTEM_TYPE := ext4
# Free space for installing GApps from recovery. Without it the images come out full
BOARD_SYSTEMIMAGE_EXTFS_INODE_COUNT := -1
BOARD_SYSTEMIMAGE_PARTITION_RESERVED_SIZE := 157286400
BOARD_PRODUCTIMAGE_EXTFS_INODE_COUNT := -1
BOARD_PRODUCTIMAGE_PARTITION_RESERVED_SIZE := 419430400
TARGET_COPY_OUT_PRODUCT := product
TARGET_COPY_OUT_VENDOR := vendor
BOARD_ROOT_EXTRA_FOLDERS := efs optics prism omr

# Super: same sizes on the SM-A013F, SM-A013G, SM-A013M and SM-M013F
BOARD_SUPER_PARTITION_SIZE := 2365587456
BOARD_SUPER_PARTITION_GROUPS := main

ifneq ($(A01CORE_ODIN),true)
# Universal ZIP: system and product only. The vendor and odm already on the phone
# are kept, so 192 MiB of the 2361393152 bytes in the group are reserved for them.
BOARD_MAIN_PARTITION_LIST := system product
BOARD_MAIN_SIZE := 2160066560
else
# Odin package: includes the vendor and odm of the extracted firmware. It only
# fits the model of that firmware.
FIRMWARE_PATH := $(DEVICE_PATH)/prebuilt/firmware
ifneq ($(words $(wildcard $(addprefix $(FIRMWARE_PATH)/,vendor.img odm.img vbmeta.img firmware.mk))),4)
$(error Stock firmware is missing: run $(DEVICE_PATH)/tools/extract-firmware.py)
endif
include $(FIRMWARE_PATH)/firmware.mk
BOARD_MAIN_PARTITION_LIST := system vendor product odm
BOARD_MAIN_SIZE := 2361393152
BOARD_BUILD_SUPER_IMAGE_BY_DEFAULT := true
BOARD_PREBUILT_VENDORIMAGE := $(FIRMWARE_PATH)/vendor.img
BOARD_PREBUILT_ODMIMAGE := $(FIRMWARE_PATH)/odm.img
TARGET_COPY_OUT_ODM := odm
TARGET_SKIP_OTA_PACKAGE := true
endif

# Recovery: use TWRP or OrangeFox. Do not flash the generated recovery.img;
# the build only needs its recovery.fstab to create the ZIP.
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 33554432
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/rootdir/recovery.fstab
TARGET_OTA_ASSERT_DEVICE := a01core

# AVB: vbmeta with verification disabled (requires an unlocked bootloader).
# Do not flash the vbmeta generated here: see the README.
BOARD_AVB_ENABLE := true
BOARD_AVB_MAKE_VBMETA_IMAGE_ARGS += --flags 3

# Required on non-A/B devices, even if the generated recovery.img is not flashed
BOARD_AVB_RECOVERY_KEY_PATH := external/avb/test/data/testkey_rsa4096.pem
BOARD_AVB_RECOVERY_ALGORITHM := SHA256_RSA4096
BOARD_AVB_RECOVERY_ROLLBACK_INDEX := 1
BOARD_AVB_RECOVERY_ROLLBACK_INDEX_LOCATION := 1

# VNDK
BOARD_VNDK_VERSION := current
