# Literature validation and experimental pathway

## Benchmark used

Qi et al. reported a nitrogen micromachined Joule–Thomson cooler operating at 11.1 MPa high pressure and 0.24 MPa low pressure. Their reported cooler reached 88.5 K from a 295 K start in 30 minutes. The published device dimensions were 60.0 × 9.5 × 1.3 mm³, and the paper also reported a maximum cooling power of 146.9 mW at 153 K.

Source: [Cooling characteristics of a nitrogen micromachined Joule–Thomson cooler operating from 88.5 K to 295 K](https://doi.org/10.1016/j.applthermaleng.2023.120361)

## Reproducible comparison

The script `scripts/literature_validation.py` applies the reported pressures and 295 K supply temperature to the current recuperator/JT model. The model predicts a JT outlet near 85.5 K, compared with the reported 88.5 K cold-stage endpoint. The absolute temperature difference is approximately 3 K, or about 3.4%.

This is a plausibility benchmark, not a full validation: the publication's exact mass-flow history, detailed heat-leak path, wall thermal mass, restriction geometry, and transient boundary conditions are not all represented in the current model. The reported 30-minute cooldown therefore remains a target for a future calibrated transient model rather than a number to claim as independently reproduced.

## Two-phase pressure-drop model

`src/coldstage/two_phase.py` implements a homogeneous-equilibrium model (HEM):

- nitrogen vapour quality is obtained from low-pressure enthalpy,
- liquid and vapour properties are mixed using homogeneous specific volume,
- frictional pressure loss is integrated cell-by-cell,
- acceleration pressure loss is included as quality increases toward saturated vapour.

The current baseline gives an inlet quality of approximately 0.337 for the modeled cold tip. For the 0.60 mm × 0.20 mm, 16-channel geometry, the estimated two-phase pressure drop is approximately 0.175 kPa, split into frictional and acceleration components.

HEM is appropriate as a transparent first screen, but microchannel two-phase pressure-drop experiments often show meaningful deviation from homogeneous predictions. A separated-flow or flow-pattern-based correlation should be the next model comparison.

## Safe experimental validation plan

Do not construct the full 11 MPa cryogenic loop without a supervised laboratory, pressure-rated components, relief devices, remote operation, and formal hazard review. A staged validation pathway is safer:

1. Validate pressure sensors and data acquisition with a low-pressure air loop.
2. Measure single-phase pressure drop through interchangeable channel restrictions.
3. Validate the thermal time constant using an electrically heated dummy detector.
4. Use a supervised cryogenic facility only for the two-phase nitrogen stage.
5. Compare measured pressure drop, quality/temperature history, and cooldown curve against the model with uncertainty bands.


