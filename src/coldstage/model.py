"""Physics-informed reduced-order model for a miniature cold stage.

The model is deliberately transparent. It is a system-level design model, not
a replacement for a validated two-phase cryogenic CFD model.
"""

from dataclasses import dataclass
import numpy as np
from CoolProp.CoolProp import PropsSI


@dataclass(frozen=True)
class ColdStageParameters:
    fluid: str = "Nitrogen"
    # The modeled cold stage is downstream of a separate precooler. A
    # room-temperature JT valve cannot honestly be used to claim 120 K cooling.
    ambient_temperature: float = 180.0       # K, precooler/shield temperature
    initial_temperature: float = 180.0       # K
    inlet_temperature: float = 180.0         # K, pre-cooled high-pressure stream
    inlet_pressure: float = 11.0e6           # Pa
    outlet_pressure: float = 0.24e6          # Pa
    mass_flow: float = 14.0e-6               # kg/s
    heat_load: float = 0.010                 # W
    thermal_mass: float = 0.80               # J/K
    parasitic_conductance: float = 2.5e-4    # W/K
    cooling_efficiency: float = 0.30         # reduced-order closure factor
    time_end: float = 1800.0                 # s
    time_step: float = 1.0                   # s


@dataclass
class SimulationResult:
    time: np.ndarray
    temperature: np.ndarray
    jt_temperature: float
    cooling_capacity: float
    parameters: ColdStageParameters


def jt_outlet_temperature(fluid: str, inlet_pressure: float, inlet_temperature: float,
                          outlet_pressure: float) -> float:
    """Return outlet temperature for an idealized steady throttling process.

    A throttling valve is modeled as isenthalpic: h_in = h_out. CoolProp is
    used to invert (P, h) back to temperature at the lower pressure.
    """
    if outlet_pressure <= 0 or inlet_pressure <= 0:
        raise ValueError("Pressures must be positive")
    if outlet_pressure >= inlet_pressure:
        return float(inlet_temperature)
    h_in = PropsSI("H", "P", inlet_pressure, "T", inlet_temperature, fluid)
    return float(PropsSI("T", "P", outlet_pressure, "H", h_in, fluid))


class ColdStage:
    """Transient lumped cold-stage model with an explicit cooling closure."""

    def __init__(self, parameters: ColdStageParameters):
        self.p = parameters
        if parameters.thermal_mass <= 0 or parameters.time_step <= 0:
            raise ValueError("thermal_mass and time_step must be positive")

    def expansion_temperature(self) -> float:
        return jt_outlet_temperature(
            self.p.fluid, self.p.inlet_pressure,
            self.p.inlet_temperature, self.p.outlet_pressure
        )

    def cooling_capacity(self, jt_temperature: float) -> float:
        """Estimate available cooling power in the reduced-order model.

        The expression maps the JT temperature lift to useful cold-stage power.
        It is a placeholder closure to be replaced by a distributed exchanger
        model during validation; keeping it isolated makes that upgrade safe.
        """
        temperature_lift = max(self.p.ambient_temperature - jt_temperature, 0.0)
        return max(0.0, self.p.mass_flow * 1040.0 * temperature_lift
                   * self.p.cooling_efficiency)

    def run(self) -> SimulationResult:
        return self.run_with_cooling(self.expansion_temperature(),
                                     self.cooling_capacity(self.expansion_temperature()))

    def run_with_cooling(self, jt_temperature: float,
                         available_cooling: float) -> SimulationResult:
        """Run the transient stage using externally supplied cooler performance."""
        n = int(round(self.p.time_end / self.p.time_step)) + 1
        time = np.linspace(0.0, self.p.time_end, n)
        temperature = np.empty(n)
        temperature[0] = self.p.initial_temperature
        capacity = max(0.0, float(available_cooling))

        for i in range(1, n):
            t_prev = temperature[i - 1]
            heat_leak = self.p.parasitic_conductance * (
                self.p.ambient_temperature - t_prev
            )
            # Cooling is reduced as the cold stage approaches the JT stream.
            useful_cooling = capacity * max(
                0.0, min(1.0, (t_prev - jt_temperature) /
                         max(self.p.ambient_temperature - jt_temperature, 1e-9))
            )
            d_temperature = (
                self.p.heat_load + heat_leak - useful_cooling
            ) / self.p.thermal_mass
            temperature[i] = max(jt_temperature, t_prev + self.p.time_step * d_temperature)

        return SimulationResult(time, temperature, jt_temperature, capacity, self.p)


def design_score(result: SimulationResult, target_temperature: float = 120.0) -> dict:
    """Return interpretable metrics for comparing candidate designs."""
    below = np.flatnonzero(result.temperature <= target_temperature)
    cooldown = float(result.time[below[0]]) if below.size else np.inf
    return {
        "jt_temperature_K": result.jt_temperature,
        "cooling_capacity_W": result.cooling_capacity,
        "cooldown_time_s": cooldown,
        "final_temperature_K": float(result.temperature[-1]),
        "target_temperature_K": target_temperature,
    }


