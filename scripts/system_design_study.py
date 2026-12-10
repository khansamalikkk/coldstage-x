"""Couple channel screening to transient detector cooldown performance."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from coldstage.channel import ChannelGeometry, screen_geometry
from coldstage.model import ColdStage, ColdStageParameters, design_score


def main() -> None:
    rows = []
    for width in (0.30e-3, 0.60e-3, 1.00e-3):
        for height in (0.10e-3, 0.20e-3, 0.40e-3):
            for channels in (4, 8, 16):
                geometry = ChannelGeometry(width=width, height=height, channels=channels)
                channel = screen_geometry(geometry)
                params = ColdStageParameters(
                    mass_flow=14e-6,
                    heat_load=0.010,
                    thermal_mass=0.80,
                    parasitic_conductance=2.5e-4,
                    time_end=1800.0,
                )
                stage = ColdStage(params)
                transient = stage.run_with_cooling(
                    channel.jt_temperature_K,
                    channel.cold_tip_capacity_W,
                )
                metrics = design_score(transient)
                rows.append({
                    "width_mm": width * 1e3,
                    "height_mm": height * 1e3,
                    "channels": channels,
                    "ua_W_K": channel.ua_W_K,
                    "dp_high_kPa": channel.pressure_drop_high_Pa / 1e3,
                    "jt_temperature_K": channel.jt_temperature_K,
                    "cooldown_time_s": metrics["cooldown_time_s"],
                    "final_temperature_K": metrics["final_temperature_K"],
                })

    table = pd.DataFrame(rows)
    table["system_score"] = (
        table["cooldown_time_s"].replace(float("inf"), 1e6)
        + 100.0 * table["final_temperature_K"] / 300.0
        + 5.0 * table["dp_high_kPa"]
    )
    table = table.sort_values("system_score").reset_index(drop=True)
    output = ROOT / "outputs" / "system_design_study.csv"
    output.parent.mkdir(exist_ok=True)
    table.to_csv(output, index=False)
    print(table.head(12).to_string(index=False))
    print(f"\nSaved system-level ranking to {output}")


if __name__ == "__main__":
    main()


