# ColdStage-X: final technical report

## Abstract

ColdStage-X is a model-based design study for a miniature cryogenic cold stage intended to stabilize an infrared detector. The system is represented as a pre-cooled high-pressure nitrogen stream, a distributed counter-flow recuperator, an isenthalpic Joule–Thomson restriction, and a lumped detector thermal mass. The project combines real-fluid property calculations, thermal-fluid screening correlations, transient response, uncertainty propagation, and Pareto ranking in a reproducible Python workflow.

## System architecture

```text
180 K precooler → high-pressure channel → JT restriction → cold detector stage
                       ↑                         ↓
                       └── low-pressure return / recuperator ──┘
```

The 180 K precooling boundary is deliberate. A room-temperature nitrogen JT valve does not honestly support a 120 K cryogenic claim in this configuration. The modeled architecture therefore treats precooling as a separate upstream subsystem.

## Methods

### Thermodynamics

The restriction is modeled as a steady throttling process:

\[
h_{in}=h_{out}
\]

CoolProp supplies real-fluid enthalpy and temperature states. Cold-tip capacity is estimated from the enthalpy rise between the JT outlet state and the low-pressure return state:

\[
\dot Q_{cold}=\dot m(h_{return}-h_{JT})
\]

### Recuperator

The recuperator is discretized into finite cells. Each cell transfers heat between the incoming high-pressure stream and the returning low-pressure stream. A fixed-point iteration couples the recuperator outlet temperature to the JT outlet temperature.

### Channel screening

Candidate rectangular channels are evaluated using hydraulic diameter, Reynolds number, laminar/turbulent Nusselt correlations, gas-side heat-transfer coefficients, friction factor, and estimated pressure drop. This is a screening model rather than fabrication certification.

### Transient detector model

The cold stage uses a lumped thermal balance:

\[
C\frac{dT}{dt}=Q_{load}+G(T_{shield}-T)-Q_{cold}(T)
\]

This gives cooldown time and final detector temperature for each candidate geometry.

### Two-phase pressure drop

The cold tip now includes a homogeneous-equilibrium model. Vapour quality is obtained from the low-pressure enthalpy state, and frictional plus accelerational pressure losses are integrated along the channel. For the baseline 0.60 mm × 0.20 mm, 16-channel case, the predicted inlet quality is approximately 0.337 and the estimated two-phase pressure drop is approximately 0.175 kPa.

## Representative result

The current screening study identifies a 1.0 mm × 0.1 mm, 16-channel candidate as the fastest nominal design, with approximately 23 s cooldown and an estimated final temperature near 86.5 K. A 1.0 mm × 0.4 mm, 16-channel candidate is the more conservative hydraulic choice, with approximately 26 s cooldown and very small estimated high-pressure loss.

The JT outlet temperature reaches nitrogen's low-pressure saturation region near 85.5 K in the stronger-recuperation cases. This creates a physically meaningful plateau: geometry improvements then affect cooling margin, cooldown, and pressure loss more than the nominal JT temperature itself.

## Uncertainty and robustness

The uncertainty study perturbs mass flow, supply temperature, and effective conductance using a fixed random seed. Designs are ranked using the 95th-percentile JT temperature and pressure drop. Four candidates remain Pareto-optimal in the current screening space.

## Literature benchmark

The model was benchmarked against the published nitrogen micromachined-cooler case at 11.1 MPa high pressure and 0.24 MPa low pressure. The paper reports an 88.5 K endpoint from a 295 K start. The current model predicts a 85.50 K JT outlet, an absolute difference of approximately 3.0 K or 3.4%. This is a useful plausibility check, not a complete transient validation: the paper's exact mass-flow history, heat leaks, wall thermal mass, and restriction details are not fully reproduced. The reported 30-minute cooldown remains a calibration target.

## Limitations

- The two-phase pressure drop is currently a homogeneous-equilibrium screen; separated-flow and flow-pattern corrections remain future work.
- The recuperator uses constant effective heat capacity in its first reduced-order version.
- Manifold losses, wall conduction, radiation, contact resistance, and manufacturing tolerances require separate models.
- The cold-stage thermal mass and parasitic conductance are assumed rather than experimentally identified.
- The current results should guide design decisions, not be used as fabrication or pressure-safety approval.

## Validation plan

1. Compare the CoolProp JT states against an independent property package or HYSYS result.
2. Replace the two-phase section with a homogeneous-equilibrium pressure-drop model.
3. Validate the recuperator against a published micromachined-cooler cooldown curve.
4. Build a safe low-pressure benchtop airflow rig to measure pressure drop and thermal time constant.
5. Use OpenFOAM only after the reduced-order model identifies a small number of geometries worth detailed CFD.

## Interview explanation

> I treated the infrared detector as a thermal system rather than starting with a software package. I first established the real-fluid JT state using constant enthalpy, then added a counter-flow recuperator, channel-level pressure-drop estimates, a transient detector model, and uncertainty-based design ranking. The main result was that nitrogen reaches a saturation-temperature plateau, so the design objective shifts from simply lowering JT temperature to balancing cooldown time, capacity, hydraulic loss, and robustness.


