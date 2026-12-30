#
# SPDX-License-Identifier: Apache-2.0
#

# O aparelho saiu de fabrica com Android 10
PRODUCT_SHIPPING_API_LEVEL := 29

# O vendor stock (Android 10) e mantido, entao o system precisa do VNDK 29
PRODUCT_EXTRA_VNDK_VERSIONS := 29

# Particoes dinamicas. Compilamos system e product; vendor e odm sao os de
# fabrica, ja prontos. As quatro saem juntas na super.img.
PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_BUILD_SUPER_PARTITION := true
PRODUCT_BUILD_VENDOR_IMAGE := false
PRODUCT_BUILD_ODM_IMAGE := false
PRODUCT_BUILD_RECOVERY_IMAGE := false

# Tela 720x1480, 320 dpi
PRODUCT_AAPT_CONFIG := normal
PRODUCT_AAPT_PREF_CONFIG := xhdpi
PRODUCT_CHARACTERISTICS := phone

# Primeiro estagio do boot
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/rootdir/fstab.mt6739:$(TARGET_COPY_OUT_RAMDISK)/fstab.mt6739

# go_defaults.mk grava low_ram no vendor, que nao geramos: repetir no product
PRODUCT_PRODUCT_PROPERTIES += \
    ro.config.low_ram=true

PRODUCT_SOONG_NAMESPACES += \
    $(LOCAL_PATH)
