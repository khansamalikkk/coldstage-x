"""Distributed counter-flow recuperator coupled to a JT restriction."""

from dataclasses import dataclass
import numpy as np
from CoolProp.CoolProp import PropsSI

from .model import jt_outlet_temperature


@dataclass(frozen=True)
class RecuperatorParameters:
    fluid: str = "Nitrogen"
    high_pressure: float = 11.0e6
    low_pressure: float = 0.24e6
    supply_temperature: float = 180.0
    mass_flow: float = 14.0e-6
    overall_ua: float = 0.018       # W/K, effective total conductance
    cells: int = 40
    cp: float = 1040.0              # J/(kg K), first reduced-order version
    max_iterations: int = 200
    tolerance: float = 1e-5


@dataclass
class RecuperatorResult:
    high_pressure_outlet_temperature: float
    jt_temperature: float
    low_pressure_return_temperature: float
    heat_recovered: float
    cold_tip_capacity: float
    iterations: int
    high_pressure_profile: np.ndarray
    low_pressure_profile: np.ndarray


def _counterflow_pass(t_hot_in: float, t_cold_in_at_cold_end: float,
                      p: RecuperatorParameters) -> tuple[np.ndarray, np.ndarray]:
    """March one counter-flow pass from high-pressure inlet to JT outlet."""
    if p.cells < 2:
        raise ValueError("cells must be at least 2")
    ch = p.mass_flow * p.cp
    cc = p.mass_flow * p.cp
    ua_cell = p.overall_ua / p.cells
    cr = min(ch, cc) / max(ch, cc)
    ntu = ua_cell / min(ch, cc)
    if abs(cr - 1.0) < 1e-12:
        effectiveness = ntu / (1.0 + ntu)
    else:
        effectiveness = (1.0 - np.exp(-ntu * (1.0 - cr))) / (
            1.0 - cr * np.exp(-ntu * (1.0 - cr))
        )

    hot = np.empty(p.cells + 1)
    # With zero heat transfer, the return stream must remain at its inlet
    # temperature everywhere; fill the profile before marching to avoid
    # undefined interior boundary values.
    cold = np.full(p.cells + 1, t_cold_in_at_cold_end, dtype=float)
    hot[0] = t_hot_in
    cold[-1] = t_cold_in_at_cold_end
    for i in range(p.cells):
        q = effectiveness * min(ch, cc) * max(hot[i] - cold[i + 1], 0.0)
        hot[i + 1] = hot[i] - q / ch
        cold[i] = cold[i + 1] + q / cc
    return hot, cold


def simulate_recuperator(p: RecuperatorParameters) -> RecuperatorResult:
    """Solve the coupled recuperator/JT fixed point.

    The high-pressure stream is precooled in the counter-flow exchanger,
    expands isenthalpically, and returns through the low-pressure side. The
    resulting JT temperature is fed back as the cold-end boundary condition.
    """
    if p.mass_flow <= 0 or p.overall_ua < 0:
        raise ValueError("mass_flow must be positive and overall_ua non-negative")
    jt_guess = jt_outlet_temperature(
        p.fluid, p.high_pressure, p.supply_temperature, p.low_pressure
    )
    hot = cold = None
    for iteration in range(1, p.max_iterations + 1):
        hot, cold = _counterflow_pass(p.supply_temperature, jt_guess, p)
        new_jt = jt_outlet_temperature(
            p.fluid, p.high_pressure, hot[-1], p.low_pressure
        )
        updated = 0.5 * jt_guess + 0.5 * new_jt
        if abs(updated - jt_guess) < p.tolerance:
            jt_guess = updated
            break
        jt_guess = updated
    else:
        raise RuntimeError("recuperator/JT coupling did not converge")

    # Recompute profiles using the converged JT temperature.
    hot, cold = _counterflow_pass(p.supply_temperature, jt_guess, p)
    q_recovered = p.mass_flow * p.cp * (p.supply_temperature - hot[-1])
    h_high_pressure = PropsSI("H", "P", p.high_pressure, "T", hot[-1], p.fluid)
    h_low_pressure_return = PropsSI("H", "P", p.low_pressure, "T", cold[0], p.fluid)
    q_cold_tip = max(0.0, p.mass_flow * (h_low_pressure_return - h_high_pressure))
    return RecuperatorResult(
        high_pressure_outlet_temperature=float(hot[-1]),
        jt_temperature=float(jt_guess),
        low_pressure_return_temperature=float(cold[0]),
        heat_recovered=float(q_recovered),
        cold_tip_capacity=float(q_cold_tip),
        iterations=iteration,
        high_pressure_profile=hot,
        low_pressure_profile=cold,
    )


