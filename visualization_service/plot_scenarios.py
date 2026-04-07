from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt


SAMPLES_DIR = Path("outputs/scenario_samples")
PLOTS_DIR = Path("outputs/plots")
PLOTS_DIR.mkdir(parents=True, exist_ok=True)


def plot_window(file_path):
    df = pd.read_csv(file_path)

    plt.figure(figsize=(8, 6))
    plt.plot(df["Local_X"], df["Local_Y"], marker="o", markersize=2)

    plt.title(file_path.stem)
    plt.xlabel("Local_X")
    plt.ylabel("Local_Y")
    plt.grid(True)

    output_file = PLOTS_DIR / f"{file_path.stem}.png"
    plt.savefig(output_file, dpi=200, bbox_inches="tight")
    plt.close()

    print(f"Saved plot: {output_file}")


def main():
    for csv_file in SAMPLES_DIR.glob("*.csv"):
        plot_window(csv_file)


if __name__ == "__main__":
    main()