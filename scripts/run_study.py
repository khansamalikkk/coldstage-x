"""Run a small design study and save reproducible outputs."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib.pyplot as plt
import pandas as pd

from coldstage import ColdStage, ColdStageParameters, design_score


def main() -> None:
    output_dir = ROOT / "outputs"
    output_dir.mkdir(exist_ok=True)
    cases = []
    for mass_flow in (8e-6, 14e-6, 20e-6):
        for heat_load in (0.005, 0.010, 0.020):
            params = ColdStageParameters(mass_flow=mass_flow, heat_load=heat_load)
            result = ColdStage(params).run()
            row = {"mass_flow_kg_s": mass_flow, "heat_load_W": heat_load}
            row.update(design_score(result))
            cases.append(row)

    table = pd.DataFrame(cases)
    table.to_csv(output_dir / "coldstage_study.csv", index=False)

    baseline = ColdStage(ColdStageParameters()).run()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].plot(baseline.time / 60, baseline.temperature, linewidth=2)
    axes[0].axhline(120, color="tab:red", linestyle="--", label="120 K target")
    axes[0].set(xlabel="Time [min]", ylabel="Cold-stage temperature [K]",
                title="Baseline cooldown")
    axes[0].legend()
    pivot = table.pivot(index="heat_load_W", columns="mass_flow_kg_s",
                        values="final_temperature_K")
    image = axes[1].imshow(pivot.values, origin="lower", aspect="auto", cmap="viridis")
    axes[1].set(xticks=range(len(pivot.columns)),
                xticklabels=[f"{x*1e6:.0f}" for x in pivot.columns],
                yticks=range(len(pivot.index)),
                yticklabels=[f"{x*1e3:.0f}" for x in pivot.index],
                xlabel="Mass flow [mg/s]", ylabel="Heat load [mW]",
                title="Final temperature [K]")
    fig.colorbar(image, ax=axes[1])
    fig.tight_layout()
    fig.savefig(output_dir / "coldstage_study.png", dpi=180)
    print(table.to_string(index=False))
    print(f"\nSaved results to {output_dir}")


if __name__ == "__main__":
    main()


