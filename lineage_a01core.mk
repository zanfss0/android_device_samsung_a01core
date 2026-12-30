#
# SPDX-License-Identifier: Apache-2.0
#

# Android Go
$(call inherit-product, $(SRC_TARGET_DIR)/product/go_defaults.mk)

# Base de telefone, somente 32 bits
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)

# LineageOS (conjunto minimo, variante Go)
$(call inherit-product, vendor/lineage/config/common_mini_go_phone.mk)
$(call inherit-product, vendor/lineage/config/telephony.mk)

$(call inherit-product, device/samsung/a01core/device.mk)

PRODUCT_NAME := lineage_a01core
PRODUCT_DEVICE := a01core
PRODUCT_BRAND := samsung
PRODUCT_MANUFACTURER := samsung

# Modelo e fingerprint da firmware extraida. Sem ela, o BoardConfig.mk avisa.
-include device/samsung/a01core/prebuilt/firmware/firmware.mk
PRODUCT_MODEL := $(FIRMWARE_MODEL)

PRODUCT_GMS_CLIENTID_BASE := android-samsung

BUILD_FINGERPRINT := $(FIRMWARE_FINGERPRINT)

PRODUCT_BUILD_PROP_OVERRIDES += \
    PRIVATE_BUILD_DESC="$(FIRMWARE_DESC)"
