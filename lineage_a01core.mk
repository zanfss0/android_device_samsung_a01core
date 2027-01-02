#
# SPDX-License-Identifier: Apache-2.0
#

# Android Go
$(call inherit-product, $(SRC_TARGET_DIR)/product/go_defaults.mk)

# Phone base, 32-bit only
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)

# LineageOS (minimal set, Go variant)
$(call inherit-product, vendor/lineage/config/common_mini_go_phone.mk)
$(call inherit-product, vendor/lineage/config/telephony.mk)

$(call inherit-product, device/samsung/a01core/device.mk)

PRODUCT_NAME := lineage_a01core
PRODUCT_DEVICE := a01core
PRODUCT_BRAND := samsung
PRODUCT_MANUFACTURER := samsung
PRODUCT_MODEL := Galaxy A01 Core

PRODUCT_GMS_CLIENTID_BASE := android-samsung

# The exact model is read from the vendor of the device at boot: see system.prop
