PRJ_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..)
SRC_ROOT := $(PRJ_ROOT)/$(SRC_DIR)
SCRIPTS_ROOT := $(PRJ_ROOT)/scripts
BUILD_OUT := $(PRJ_ROOT)/build

# Sources without the testbenches, each folder with sources is an include folder
VLOG_SRC := $(shell find $(SRC_ROOT)/ -type f \( -iname "*.v" -o -iname "*.sv" \) ! -iname "*_tb.v")
VLOG_HDR := $(shell find $(SRC_ROOT)/ -type f \( -iname "*.vh" -o -iname "*.svh" \))
INCLUDE_FLAGS := $(addprefix -I,$(sort $(dir $(VLOG_SRC) $(VLOG_HDR))))
# Memory files are linked into the folder in which yosys runs, so $$readmemh("<name>.mem") finds them
MEM_SRC := $(shell find $(SRC_ROOT)/ -type f \( -iname "*.mem" -o -iname "*.hex" \))
LINK_MEM = $(if $(MEM_SRC),ln -sf $(MEM_SRC) $(BUILD_OUT)/synth/,)
# Multiplications (*) use the DSP blocks, DSP=0 builds them with LUTs. Yosys ignores (* use_dsp *) for the
# iCE40 and does not fall back to LUTs, if the FPGA has too few DSP blocks (UP5K: 8)
DSP ?= 1

ifeq ($(DEVICE),AMD)
    BITEXT := bit
else
    BITEXT := bin
endif


print-paths:
	@echo "PRJ_ROOT  = $(PRJ_ROOT)"
	@echo "SRC_ROOT  = $(SRC_ROOT)"
	@echo "SCRIPTS_ROOT  = $(SCRIPTS_ROOT)"
	@echo "BUILD_OUT = $(BUILD_OUT)"


.PHONY: all
all: clean synthesize bitstream

.PHONY: synthesize
synthesize: $(BUILD_OUT)/synth/$(TOP).json

.PHONY: bitstream
bitstream: $(BUILD_OUT)/$(TOP).$(BITEXT)

.PHONY: wave
wave: $(BUILD_OUT)/sim/$(TOP).vcd
	gtkwave $(BUILD_OUT)/sim/$(TOP).vcd

.PHONY: flash
flash: $(BUILD_OUT)/$(TOP).$(BITEXT)
	openFPGALoader --cable dirtyJtag --reset --bitstream $(BUILD_OUT)/$(TOP).$(BITEXT)

# Only the results of these scripts, build/ can hold other ones as well
.PHONY: clean
clean:
	rm -rf $(BUILD_OUT)/synth $(BUILD_OUT)/impl $(BUILD_OUT)/sim $(BUILD_OUT)/$(TOP).* $(BUILD_OUT)/$(TOP)_*

.PHONY: print-device print-top print-bitext
print-device:
	@echo $(DEVICE)
print-top:
	@echo $(TOP)
print-bitext:
	@echo $(BITEXT)

##################################################
## File Generation
ifeq ($(DEVICE),UP5K)
    include $(SCRIPTS_ROOT)/config_verilog_up5k.mk
else ifeq ($(DEVICE),CCGM1A1)
    include $(SCRIPTS_ROOT)/config_verilog_ccgm1a1.mk
else ifeq ($(DEVICE),AMD)
    include $(SCRIPTS_ROOT)/config_verilog_amd.mk
else
    $(error Unsupported device: $(DEVICE))
endif
