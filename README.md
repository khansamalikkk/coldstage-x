# ColdStage-X

Model-based design and optimization of a miniature cryogenic cold stage for infrared detector stabilization.

This repository contains a reduced-order, transient thermal model for a miniature cold stage supplied by a real gas expansion device. The modeled stage assumes a separate precooling stage, which is physically necessary for a nitrogen JT stage targeting approximately 120 K; a room-temperature single-stage throttling model should not be presented as a cryogenic cooler. It is intentionally software-agnostic: the first version uses Python and CoolProp, while later versions can add OpenFOAM CFD, experimental data, or a Simulink implementation.

## Problem Statement

How should the operating point and thermal architecture of a miniature cold stage be selected to reduce cooldown time while keeping the detector below a target temperature under a changing heat load?

## Scope 

- Real-fluid JT outlet-temperature calculation using CoolProp.
- Lumped transient cold-stage energy balance downstream of a precooler.
- Parasitic conduction/radiation represented by an effective thermal conductance.
- Parameter sweeps over mass flow, inlet pressure, heat load, and insulation quality.
- Distributed counter-flow recuperator model with a fixed-point JT coupling.
- Channel-geometry screening using hydraulic diameter, Reynolds number, heat-transfer correlations, and pressure-drop estimates.
- Reproducible Monte-Carlo uncertainty analysis and Pareto filtering.
- System-level ranking that couples channel performance to detector cooldown.
- Enthalpy-based cold-tip capacity from the high-pressure stream and low-pressure return state.
- Homogeneous-equilibrium two-phase pressure-drop screen with frictional and accelerational terms.
- Literature benchmark against a published nitrogen micromachined JT cooler.
- Basic objective function for design comparison.
- Unit tests for thermodynamic and numerical sanity checks.

The reduced-order thermal closure is an explicit modeling assumption, not a claim that the model replaces a two-phase CFD or cryogenic test campaign. The current cold-tip capacity is enthalpy-based, while the channel model still uses screening correlations and a single-phase recuperator approximation. The assumptions are documented in the source files so the model can be upgraded without changing the study interface.

## Quick start

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py scripts\run_study.py
```

Outputs are written to `outputs/coldstage_study.csv` and `outputs/coldstage_study.png`.

Run checks with:

```powershell
py -m pytest
```

The project also includes an interactive ColdStage-X dashboard in the IDE canvas. It lets a reviewer select a screened channel design, inspect the transient cooldown curve, compare thermal and hydraulic metrics, and follow the model chain from precooling to detector stabilization.

Run the two-phase and literature checks with:

```powershell
py scripts\two_phase_screen.py
py scripts\literature_validation.py
```
