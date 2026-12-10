"""Run the homogeneous-equilibrium two-phase pressure-drop screen."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib.pyplot as plt
import pandas as pd
from CoolProp.CoolProp import PropsSI

from coldstage.channel import ChannelGeometry
from coldstage.heat_exchanger import RecuperatorParameters, simulate_recuperator
from coldstage.two_phase import homogeneous_pressure_drop


def main() -> None:
    base = RecuperatorParameters()
    recup = simulate_recuperator(base)
    h_hp = PropsSI("H", "P", base.high_pressure, "T", recup.high_pressure_outlet_temperature, base.fluid)
    cases = []
    for channels in (4, 8, 16, 32):
        geometry = ChannelGeometry(width=0.60e-3, height=0.20e-3, channels=channels)
        result = homogeneous_pressure_drop(base.fluid, base.low_pressure, h_hp,
                                          base.mass_flow, geometry)
        cases.append({
            "channels": channels,
            "inlet_quality": result.inlet_quality,
            "pressure_drop_kPa": result.pressure_drop_Pa / 1e3,
            "frictional_drop_kPa": result.frictional_pressure_drop_Pa / 1e3,
            "accelerational_drop_kPa": result.accelerational_pressure_drop_Pa / 1e3,
            "mean_density_kg_m3": result.average_density_kg_m3,
            "mean_velocity_m_s": result.average_velocity_m_s,
        })
    table = pd.DataFrame(cases)
    output = ROOT / "outputs" / "two_phase_screen.csv"
    output.parent.mkdir(exist_ok=True)
    table.to_csv(output, index=False)

    geometry = ChannelGeometry(width=0.60e-3, height=0.20e-3, channels=16)
    result = homogeneous_pressure_drop(base.fluid, base.low_pressure, h_hp,
                                      base.mass_flow, geometry)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].plot(range(len(result.pressure_profile_Pa)), result.pressure_profile_Pa / 1e3, linewidth=2)
    axes[0].set(xlabel="Cell index", ylabel="Pressure [kPa]", title="Two-phase pressure profile")
    axes[1].plot(range(len(result.quality_profile)), result.quality_profile, linewidth=2)
    axes[1].set(xlabel="Cell index", ylabel="Vapour quality [-]", title="Evaporation path")
    fig.tight_layout()
    fig.savefig(ROOT / "outputs" / "two_phase_screen.png", dpi=180)
    print(table.to_string(index=False))
    print(f"\nSaved two-phase results to {output}")


if __name__ == "__main__":
    main()


