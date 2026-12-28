# Build with the open source tools: make bitstream (in the devenv shell, see fpga.nix)
# Results in build/

# --- Settings for Lattice ICE40UP5K
DEVICE = UP5K
PACKAGE = sg48
# --- Settings for CologneChip GateMate A1
#DEVICE = CCGM1A1
# --- Settings for AMD Spartan-7 S50 for ENV5
#DEVICE = AMD
#PACKAGE = xc7s50ftgb196-1
# --- Settings for AMD Artix-7 100T for Arty A7
#DEVICE = AMD
#PACKAGE = xc7a100tcsg324-1

# --- Settings for the design
TOP = TOP_MODULE
FREQ = 25
# Multiplications in DSP blocks (1) or LUTs (0)
DSP = 1

SRC_DIR = designs
include scripts/config.mk
