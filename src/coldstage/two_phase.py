"""Homogeneous-equilibrium two-phase pressure-drop screen for the cold tip."""

from dataclasses import dataclass
import math
import numpy as np
from CoolProp.CoolProp import PropsSI

from .channel import ChannelGeometry


@dataclass
class TwoPhasePressureDropResult:
    inlet_pressure_Pa: float
    outlet_pressure_Pa: float
    pressure_drop_Pa: float
    inlet_quality: float
    outlet_quality: float
    average_density_kg_m3: float
    average_velocity_m_s: float
    frictional_pressure_drop_Pa: float
    accelerational_pressure_drop_Pa: float
    pressure_profile_Pa: np.ndarray
    quality_profile: np.ndarray


def _friction_factor(reynolds: float, relative_roughness: float) -> float:
    if reynolds <= 1e-12:
        return 0.0
    if reynolds < 2300.0:
        return 64.0 / reynolds
    return (-1.8 * math.log10((relative_roughness / 3.7) ** 1.11
                              + 6.9 / reynolds)) ** -2


def homogeneous_pressure_drop(fluid: str, pressure: float, enthalpy: float,
                              mass_flow: float, geometry: ChannelGeometry,
                              cells: int = 80) -> TwoPhasePressureDropResult:
    """Estimate adiabatic two-phase pressure loss using the HEM.

    Quality is marched from the JT outlet quality toward saturated vapor at the
    cold-tip exit. The homogeneous model treats both phases as one mixture with
    shared velocity. It is a screening model; separated-flow and two-fluid
    corrections remain future validation work.
    """
    if pressure <= 0 or mass_flow <= 0 or cells < 2:
        raise ValueError("pressure, mass_flow, and cells must be positive")
    if geometry.channels < 1:
        raise ValueError("channels must be positive")
    quality = float(PropsSI("Q", "P", pressure, "H", enthalpy, fluid))
    if not 0.0 <= quality <= 1.0:
        raise ValueError("enthalpy must represent a two-phase state at pressure")

    area = geometry.channels * geometry.area
    dh = geometry.hydraulic_diameter
    dx = geometry.length / cells
    p_profile = np.empty(cells + 1)
    x_profile = np.linspace(quality, 1.0, cells + 1)
    p_profile[0] = pressure
    frictional = 0.0
    accelerational = 0.0
    densities = []
    velocities = []

    for i in range(cells):
        p_local = max(p_profile[i], 5.0e4)
        x = min(max(float(x_profile[i]), 0.0), 1.0)
        rho_l = PropsSI("D", "P", p_local, "Q", 0, fluid)
        rho_v = PropsSI("D", "P", p_local, "Q", 1, fluid)
        mu_l = PropsSI("V", "P", p_local, "Q", 0, fluid)
        mu_v = PropsSI("V", "P", p_local, "Q", 1, fluid)
        rho = 1.0 / (x / rho_v + (1.0 - x) / rho_l)
        mu = 1.0 / (x / mu_v + (1.0 - x) / mu_l)
        velocity = mass_flow / (rho * area)
        reynolds = rho * velocity * dh / mu
        f = _friction_factor(reynolds, geometry.roughness / dh)
        dp_f = (f * dx / dh) * rho * velocity ** 2 / 2.0
        # Momentum-flux change from vaporization/acceleration.
        x_next = min(float(x_profile[i + 1]), 1.0)
        rho_next = 1.0 / (x_next / rho_v + (1.0 - x_next) / rho_l)
        velocity_next = mass_flow / (rho_next * area)
        dp_a = max(0.0, mass_flow / area * (velocity_next - velocity))
        frictional += dp_f
        accelerational += dp_a
        p_profile[i + 1] = max(5.0e4, p_local - dp_f - dp_a)
        densities.append(rho)
        velocities.append(velocity)

    return TwoPhasePressureDropResult(
        inlet_pressure_Pa=pressure,
        outlet_pressure_Pa=float(p_profile[-1]),
        pressure_drop_Pa=float(pressure - p_profile[-1]),
        inlet_quality=quality,
        outlet_quality=1.0,
        average_density_kg_m3=float(np.mean(densities)),
        average_velocity_m_s=float(np.mean(velocities)),
        frictional_pressure_drop_Pa=float(frictional),
        accelerational_pressure_drop_Pa=float(accelerational),
        pressure_profile_Pa=p_profile,
        quality_profile=x_profile,
    )


