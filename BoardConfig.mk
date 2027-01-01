#
# SPDX-License-Identifier: Apache-2.0
#

DEVICE_PATH := device/samsung/a01core

# Arquitetura: CPU de 64 bits, mas kernel e userspace de fabrica sao 32 bits
TARGET_ARCH := arm
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := armeabi-v7a
TARGET_CPU_ABI2 := armeabi
TARGET_CPU_VARIANT := cortex-a53
TARGET_USES_64_BIT_BINDER := true

# Plataforma
TARGET_BOARD_PLATFORM := mt6739
TARGET_BOOTLOADER_BOARD_NAME := k39tv1_bsp_1g_titan
TARGET_NO_BOOTLOADER := true
TARGET_SCREEN_DENSITY := 320

# O go_defaults.mk ja usa esta variavel, entao o system.prop nao entra sozinho
TARGET_SYSTEM_PROP += $(DEVICE_PATH)/system.prop

# Kernel (compilado do source)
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

# SELinux: Enforcing. Nao acrescentar androidboot.selinux=permissive aqui.
# Exige o prebuilt/kernel desta tree: o do TWRP publico e sempre permissivo.
TARGET_USES_PREBUILT_VENDOR_SEPOLICY := true
# O vendor da Samsung ja rotula fuseblk; repetir impede o init de carregar a politica
TARGET_HAS_FUSEBLK_SEPOLICY_ON_VENDOR := true
BOARD_PLAT_PRIVATE_SEPOLICY_DIR += $(DEVICE_PATH)/sepolicy/private

# O dtbo NAO e gerado de proposito: o de fabrica de cada modelo ja e o correto.

# Particoes
BOARD_FLASH_BLOCK_SIZE := 131072
BOARD_BOOTIMAGE_PARTITION_SIZE := 33554432
BOARD_CACHEIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_CACHEIMAGE_PARTITION_SIZE := 131072000
BOARD_USES_METADATA_PARTITION := true
TARGET_USERIMAGES_USE_EXT4 := true
TARGET_USERIMAGES_USE_F2FS := true
BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_PRODUCTIMAGE_FILE_SYSTEM_TYPE := ext4
# Espaco livre para instalar GApps pelo recovery. Sem isto as imagens saem cheias
BOARD_SYSTEMIMAGE_EXTFS_INODE_COUNT := -1
BOARD_SYSTEMIMAGE_PARTITION_RESERVED_SIZE := 157286400
BOARD_PRODUCTIMAGE_EXTFS_INODE_COUNT := -1
BOARD_PRODUCTIMAGE_PARTITION_RESERVED_SIZE := 419430400
TARGET_COPY_OUT_PRODUCT := product
TARGET_COPY_OUT_VENDOR := vendor
BOARD_ROOT_EXTRA_FOLDERS := efs optics prism omr

# Super: tamanhos iguais no SM-A013F, SM-A013G, SM-A013M e SM-M013F
BOARD_SUPER_PARTITION_SIZE := 2365587456
BOARD_SUPER_PARTITION_GROUPS := main

ifneq ($(A01CORE_ODIN),true)
# ZIP universal: so system e product. O vendor e o odm ficam os do aparelho,
# por isso 192 MiB dos 2361393152 do grupo sao reservados para eles.
BOARD_MAIN_PARTITION_LIST := system product
BOARD_MAIN_SIZE := 2160066560
else
# Pacote do Odin: inclui o vendor e o odm da firmware extraida. So serve no
# modelo dela.
FIRMWARE_PATH := $(DEVICE_PATH)/prebuilt/firmware
ifneq ($(words $(wildcard $(addprefix $(FIRMWARE_PATH)/,vendor.img odm.img vbmeta.img firmware.mk))),4)
$(error Falta a firmware de fabrica: rode $(DEVICE_PATH)/tools/extrair-firmware.py)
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

# Recovery: usar TWRP ou OrangeFox. O recovery.img gerado nao deve ser gravado;
# o build so precisa do recovery.fstab dele para montar o ZIP.
BOARD_RECOVERYIMAGE_PARTITION_SIZE := 33554432
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/rootdir/recovery.fstab
TARGET_OTA_ASSERT_DEVICE := a01core

# AVB: vbmeta com verificacao desativada (exige bootloader desbloqueado).
# Nao gravar o vbmeta gerado aqui: ver README.
BOARD_AVB_ENABLE := true
BOARD_AVB_MAKE_VBMETA_IMAGE_ARGS += --flags 3

# Obrigatorio em aparelhos sem A/B, mesmo sem gravar o recovery.img gerado
BOARD_AVB_RECOVERY_KEY_PATH := external/avb/test/data/testkey_rsa4096.pem
BOARD_AVB_RECOVERY_ALGORITHM := SHA256_RSA4096
BOARD_AVB_RECOVERY_ROLLBACK_INDEX := 1
BOARD_AVB_RECOVERY_ROLLBACK_INDEX_LOCATION := 1

# VNDK
BOARD_VNDK_VERSION := current
