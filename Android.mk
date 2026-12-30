#
# SPDX-License-Identifier: Apache-2.0
#

ifeq ($(TARGET_DEVICE)-$(A01CORE_ODIN),a01core-true)

# Com A01CORE_ODIN=true, "m pacote-odin" junta boot + super + vbmeta num .tar para gravar pelo Odin, no AP.
# O vbmeta e o da Samsung com as flags em 3, nao o gerado pelo build.
PACOTE_ODIN := $(PRODUCT_OUT)/$(TARGET_PRODUCT)-$(FIRMWARE_MODEL)-odin.tar

$(PACOTE_ODIN): PRIVATE_DIR := $(PRODUCT_OUT)/obj/PACKAGING/pacote_odin_intermediates
$(PACOTE_ODIN): $(PRODUCT_OUT)/boot.img $(PRODUCT_OUT)/super.img $(FIRMWARE_PATH)/vbmeta.img
	@echo "Pacote do Odin: $@"
	$(hide) rm -rf $(PRIVATE_DIR) $@
	$(hide) mkdir -p $(PRIVATE_DIR)
	$(hide) ln $(PRODUCT_OUT)/boot.img $(PRODUCT_OUT)/super.img $(PRIVATE_DIR)/
	$(hide) cp $(FIRMWARE_PATH)/vbmeta.img $(PRIVATE_DIR)/
	$(hide) tar -H ustar --owner=0 --group=0 -C $(PRIVATE_DIR) -cf $@ boot.img super.img vbmeta.img
	$(hide) rm -rf $(PRIVATE_DIR)

.PHONY: pacote-odin
pacote-odin: $(PACOTE_ODIN)

endif
