"""Screening correlations for recuperator channel geometry."""

from dataclasses import dataclass
import math

from CoolProp.CoolProp import PropsSI

from .heat_exchanger import RecuperatorParameters, RecuperatorResult, simulate_recuperator


@dataclass(frozen=True)
class ChannelGeometry:
    width: float = 0.60e-3          # m
    height: float = 0.20e-3         # m
    length: float = 0.12            # m
    channels: int = 8
    roughness: float = 1.0e-6       # m
    minor_loss_coefficient: float = 1.5

    @property
    def area(self) -> float:
        return self.width * self.height

    @property
    def wetted_perimeter(self) -> float:
        return 2.0 * (self.width + self.height)

    @property
    def hydraulic_diameter(self) -> float:
        return 4.0 * self.area / self.wetted_perimeter


@dataclass
class ChannelPerformance:
    geometry: ChannelGeometry
    ua_W_K: float
    pressure_drop_high_Pa: float
    pressure_drop_low_Pa: float
    reynolds_high: float
    reynolds_low: float
    jt_temperature_K: float
    heat_recovered_W: float
    cold_tip_capacity_W: float
    recuperator: RecuperatorResult


def _friction_factor(reynolds: float, relative_roughness: float) -> float:
    if reynolds <= 1e-12:
        return 0.0
    if reynolds < 2300.0:
        return 64.0 / reynolds
    # Haaland approximation, adequate for a first design screen.
    return (-1.8 * math.log10((relative_roughness / 3.7) ** 1.11
                              + 6.9 / reynolds)) ** -2


def _side_properties(fluid: str, pressure: float, temperature: float) -> tuple[float, float, float, float]:
    rho = PropsSI("D", "P", pressure, "T", temperature, fluid)
    mu = PropsSI("V", "P", pressure, "T", temperature, fluid)
    conductivity = PropsSI("L", "P", pressure, "T", temperature, fluid)
    cp = PropsSI("C", "P", pressure, "T", temperature, fluid)
    return float(rho), float(mu), float(conductivity), float(cp)


def screen_geometry(geometry: ChannelGeometry,
                    recuperator_parameters: RecuperatorParameters | None = None) -> ChannelPerformance:
    """Estimate thermal conductance and pressure drop for one geometry.

    This is a screening model: wall conduction, entrance effects, manifolds,
    and two-phase pressure drop are intentionally excluded and must be added
    before treating a candidate as a fabrication-ready design.
    """
    p = recuperator_parameters or RecuperatorParameters()
    if min(geometry.width, geometry.height, geometry.length) <= 0:
        raise ValueError("channel dimensions must be positive")
    if geometry.channels < 1:
        raise ValueError("channels must be positive")

    cold_guess = 110.0
    rho_h, mu_h, k_h, cp_h = _side_properties(p.fluid, p.high_pressure, p.supply_temperature)
    rho_c, mu_c, k_c, cp_c = _side_properties(p.fluid, p.low_pressure, cold_guess)
    area_total = geometry.channels * geometry.area
    velocity_h = p.mass_flow / (rho_h * area_total)
    velocity_c = p.mass_flow / (rho_c * area_total)
    dh = geometry.hydraulic_diameter
    re_h = rho_h * velocity_h * dh / mu_h
    re_c = rho_c * velocity_c * dh / mu_c
    pr_h = cp_h * mu_h / k_h
    pr_c = cp_c * mu_c / k_c
    nu_h = 3.66 if re_h < 2300 else 0.023 * re_h ** 0.8 * pr_h ** 0.4
    nu_c = 3.66 if re_c < 2300 else 0.023 * re_c ** 0.8 * pr_c ** 0.4
    h_h = nu_h * k_h / dh
    h_c = nu_c * k_c / dh
    perimeter_total = geometry.channels * geometry.wetted_perimeter
    # Equal wall temperatures are not assumed; combine both gas-side films.
    ua = 1.0 / (1.0 / (h_h * perimeter_total * geometry.length)
                + 1.0 / (h_c * perimeter_total * geometry.length))

    f_h = _friction_factor(re_h, geometry.roughness / dh)
    f_c = _friction_factor(re_c, geometry.roughness / dh)
    dp_h = (f_h * geometry.length / dh + geometry.minor_loss_coefficient) \
        * rho_h * velocity_h ** 2 / 2.0
    dp_c = (f_c * geometry.length / dh + geometry.minor_loss_coefficient) \
        * rho_c * velocity_c ** 2 / 2.0

    recup = simulate_recuperator(
        RecuperatorParameters(**{**p.__dict__, "overall_ua": ua})
    )
    return ChannelPerformance(
        geometry, ua, dp_h, dp_c, re_h, re_c, recup.jt_temperature,
        recup.heat_recovered, recup.cold_tip_capacity, recup
    )


