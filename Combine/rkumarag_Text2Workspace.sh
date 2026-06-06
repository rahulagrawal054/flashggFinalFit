#!/bin/bash

# ==============================================================================
# Step 1: Create workspaces for Measurements (Signal Strength & 2D)
# ==============================================================================

# 1. 2D Scan (r_tHq vs r_ttH)
# ----------------------------------------------------
python3 RunText2Workspace.py --mode r_2D --batch local --common_opts "-m 125.08"

# 2. r_ttH (ttH + tHW)
# ----------------------------------------------------
python3 RunText2Workspace.py --mode r_ttH_1D --batch local --common_opts "-m 125.08"
python3 RunText2Workspace.py --mode r_ttH_1D_tHq_profiled --batch local --common_opts "-m 125.08"

# 3. r_tH (tHqHad + tHqLep + tHW)
# ----------------------------------------------------
python3 RunText2Workspace.py --mode r_tHq_plus_tHW_1D --batch local --common_opts "-m 125.08"
python3 RunText2Workspace.py --mode r_tHq_plus_tHW_1D_ttH_profiled --batch local --common_opts "-m 125.08"

# 4. r_tHq (tHqHad + tHqLep)
# ----------------------------------------------------
python3 RunText2Workspace.py --mode r_tHq_1D --batch local --common_opts "-m 125.08"
python3 RunText2Workspace.py --mode r_tHq_1D_ttH_profiled --batch local --common_opts "-m 125.08"


# ==============================================================================
# Step 2: Create workspaces for Significance
# ==============================================================================

# Z_ttH (ttH + tHW)
# ----------------------------------------------------
python3 RunText2Workspace.py --mode Z_ttH --batch local --common_opts "-m 125.08"

# Z_tH (tHqHad + tHqLep + tHW)
# ----------------------------------------------------
python3 RunText2Workspace.py --mode Z_tHq_plus_tHW --batch local --common_opts "-m 125.08"

# Z_tHq (tHqHad + tHqLep)
# ----------------------------------------------------
python3 RunText2Workspace.py --mode Z_tHq --batch local --common_opts "-m 125.08"


# ==============================================================================
# Step 3: Create workspaces for Limits
# ==============================================================================

# Limit tH (tHqHad + tHqLep + tHW)
# ----------------------------------------------------
python3 RunText2Workspace.py --mode limit_tHq_plus_tHW --batch local --common_opts "-m 125.08"
python3 RunText2Workspace.py --mode limit_tHq_plus_tHW_HybridNew --batch local --common_opts "-m 125.08"

# Limit tHq (tHqHad + tHqLep)
# ----------------------------------------------------
python3 RunText2Workspace.py --mode limit_tHq --batch local --common_opts "-m 125.08"
python3 RunText2Workspace.py --mode limit_tHq_HybridNew --batch local --common_opts "-m 125.08"
