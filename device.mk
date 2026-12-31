#
# SPDX-License-Identifier: Apache-2.0
#

# O aparelho saiu de fabrica com Android 10
PRODUCT_SHIPPING_API_LEVEL := 29

# O vendor stock (Android 10) e mantido, entao o system precisa do VNDK 29
PRODUCT_EXTRA_VNDK_VERSIONS := 29

# Particoes dinamicas. Compilamos system e product; vendor e odm sao os de
# fabrica, que continuam no aparelho.
PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_BUILD_SUPER_PARTITION := true
PRODUCT_BUILD_VENDOR_IMAGE := false
PRODUCT_BUILD_ODM_IMAGE := false

# Tela 720x1480, 320 dpi
PRODUCT_AAPT_CONFIG := normal
PRODUCT_AAPT_PREF_CONFIG := xhdpi
PRODUCT_CHARACTERISTICS := phone

# Brilho e power_profile ja vem do overlay que existe no vendor de fabrica
PRODUCT_PACKAGE_OVERLAYS += $(LOCAL_PATH)/overlay

# Carregamento com o aparelho desligado
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/rootdir/init.a01core.charger.rc:$(TARGET_COPY_OUT_SYSTEM)/etc/init/init.a01core.charger.rc

# Primeiro estagio do boot
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/rootdir/fstab.mt6739:$(TARGET_COPY_OUT_RAMDISK)/fstab.mt6739

PRODUCT_SOONG_NAMESPACES += \
    $(LOCAL_PATH)
