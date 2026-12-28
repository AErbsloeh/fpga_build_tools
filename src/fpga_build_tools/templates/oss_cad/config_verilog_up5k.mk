CELLS_SYM = $(shell yosys-config --datdir)/ice40/cells_sim.v

.PHONY: synthesize
synthesize: $(BUILD_OUT)/synth/$(TOP).json $(BUILD_OUT)/synth/$(TOP).v

$(BUILD_OUT)/synth/$(TOP).json $(BUILD_OUT)/synth/$(TOP).v: $(VLOG_SRC) $(VLOG_HDR) $(MEM_SRC)
	mkdir -p $(BUILD_OUT)/synth
	$(LINK_MEM)
	cd $(BUILD_OUT)/synth && yosys \
	    -qql $(BUILD_OUT)/synth/$(TOP).log \
	    -p 'read_verilog -sv -noautowire $(INCLUDE_FLAGS) $(VLOG_SRC); hierarchy -top $(TOP); synth_ice40 $(if $(filter 0,$(DSP)),,-dsp) -top $(TOP); tee -o $(BUILD_OUT)/$(TOP)_util_sync.rpt stat -width; write_json $(BUILD_OUT)/synth/$(TOP).json; write_verilog $(BUILD_OUT)/synth/$(TOP).v;'


.PHONY: bitstream
$(BUILD_OUT)/$(TOP).bin: $(BUILD_OUT)/synth/$(TOP).json
	mkdir -p $(BUILD_OUT)/impl
	nextpnr-ice40 \
	    --up5k \
	    --package $(PACKAGE) \
	    --json $< \
	    --pcf $(SRC_ROOT)/io.pcf \
	    --asc $(BUILD_OUT)/impl/$(TOP).asc \
	    --timing-allow-fail \
	    --freq $(FREQ) \
	    2> $(BUILD_OUT)/$(TOP)_util_impl.rpt
	icetime \
	    -d up5k \
	    -P $(PACKAGE) \
	    -c $(FREQ) \
	    -p $(SRC_ROOT)/io.pcf \
	    -r $(BUILD_OUT)/$(TOP)_timing.rpt \
	    $(BUILD_OUT)/impl/$(TOP).asc
	icepack $(BUILD_OUT)/impl/$(TOP).asc $@


.PHONY: simulation
$(BUILD_OUT)/sim/$(TOP).vcd: $(BUILD_OUT)/synth/$(TOP).json
	rm -rf $(BUILD_OUT)/sim/*
	mkdir -p $(BUILD_OUT)/sim
	iverilog -D'DUMPFILE="$(BUILD_OUT)/sim/$(TOP).vcd"' -o $(BUILD_OUT)/sim/$(TOP).vvp $(PRJ_ROOT)/$(SRC_DIR)/$(TOP).v $(SRC_ROOT)/$(TOP)_tb.v $(CELLS_SYM)
	vvp -n $(BUILD_OUT)/sim/$(TOP).vvp