#
# SPDX-License-Identifier: Apache-2.0
#

# The device launched with Android 10
PRODUCT_SHIPPING_API_LEVEL := 29

# The stock vendor (Android 10) is kept, so system needs VNDK 29
PRODUCT_EXTRA_VNDK_VERSIONS := 29

# Dynamic partitions. Only system and product are built; the stock vendor and odm
# stay on the device.
PRODUCT_USE_DYNAMIC_PARTITIONS := true
PRODUCT_BUILD_SUPER_PARTITION := true
PRODUCT_BUILD_VENDOR_IMAGE := false
PRODUCT_BUILD_ODM_IMAGE := false

# Display: 720x1480, 320 dpi
PRODUCT_AAPT_CONFIG := normal
PRODUCT_AAPT_PREF_CONFIG := xhdpi
PRODUCT_CHARACTERISTICS := phone

# Brightness and power_profile already come from the overlay in the stock vendor
PRODUCT_PACKAGE_OVERLAYS += $(LOCAL_PATH)/overlay

# Offline charging
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/rootdir/init.a01core.charger.rc:$(TARGET_COPY_OUT_SYSTEM)/etc/init/init.a01core.charger.rc

# First stage boot
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/rootdir/fstab.mt6739:$(TARGET_COPY_OUT_RAMDISK)/fstab.mt6739

PRODUCT_SOONG_NAMESPACES += \
    $(LOCAL_PATH)
