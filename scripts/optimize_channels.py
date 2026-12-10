"""Screen channel geometries against thermal and hydraulic performance."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd

from coldstage.channel import ChannelGeometry, screen_geometry


def main() -> None:
    rows = []
    for width in (0.30e-3, 0.60e-3, 1.00e-3):
        for height in (0.10e-3, 0.20e-3, 0.40e-3):
            for channels in (4, 8, 16):
                geometry = ChannelGeometry(width=width, height=height, channels=channels)
                result = screen_geometry(geometry)
                rows.append({
                    "width_mm": width * 1e3,
                    "height_mm": height * 1e3,
                    "channels": channels,
                    "hydraulic_diameter_mm": geometry.hydraulic_diameter * 1e3,
                    "ua_W_K": result.ua_W_K,
                    "dp_high_kPa": result.pressure_drop_high_Pa / 1e3,
                    "dp_low_kPa": result.pressure_drop_low_Pa / 1e3,
                    "re_high": result.reynolds_high,
                    "re_low": result.reynolds_low,
                    "jt_temperature_K": result.jt_temperature_K,
                    "heat_recovered_W": result.heat_recovered_W,
                })
    table = pd.DataFrame(rows)
    # Penalize hydraulic loss while rewarding a lower JT temperature.
    table["score"] = (table["jt_temperature_K"]
                       + 0.20 * table["dp_high_kPa"]
                       + 0.05 * table["dp_low_kPa"])
    table = table.sort_values("score").reset_index(drop=True)
    output = ROOT / "outputs" / "channel_screening.csv"
    output.parent.mkdir(exist_ok=True)
    table.to_csv(output, index=False)
    print(table.head(12).to_string(index=False))
    print(f"\nSaved ranked channel candidates to {output}")


if __name__ == "__main__":
    main()


