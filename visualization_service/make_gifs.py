from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import imageio.v2 as imageio


SAMPLES_DIR = Path("outputs/scenario_samples")
GIFS_DIR = Path("outputs/gifs")
TEMP_DIR = Path("outputs/temp_frames")

GIFS_DIR.mkdir(parents=True, exist_ok=True)
TEMP_DIR.mkdir(parents=True, exist_ok=True)


def make_gif_for_window(file_path):
    df = pd.read_csv(file_path)
    frames = sorted(df["Frame_ID"].unique())

    image_paths = []

    for i, frame in enumerate(frames):
        frame_df = df[df["Frame_ID"] == frame]

        plt.figure(figsize=(6, 6))
        plt.scatter(frame_df["Local_X"], frame_df["Local_Y"])
        plt.title(f"{file_path.stem} - Frame {frame}")
        plt.xlabel("Local_X")
        plt.ylabel("Local_Y")
        plt.grid(True)

        temp_image = TEMP_DIR / f"{file_path.stem}_{i}.png"
        plt.savefig(temp_image, dpi=150, bbox_inches="tight")
        plt.close()

        image_paths.append(temp_image)

    gif_path = GIFS_DIR / f"{file_path.stem}.gif"

    with imageio.get_writer(gif_path, mode="I", duration=0.2) as writer:
        for image_path in image_paths:
            writer.append_data(imageio.imread(image_path))

    print(f"Saved GIF: {gif_path}")

    for image_path in image_paths:
        image_path.unlink(missing_ok=True)


def main():
    # just make GIFs for the first file of each scenario type
    seen_types = set()

    for csv_file in sorted(SAMPLES_DIR.glob("*.csv")):
        scenario_type = csv_file.stem.split("_window_")[0]
        if scenario_type not in seen_types:
            make_gif_for_window(csv_file)
            seen_types.add(scenario_type)


if __name__ == "__main__":
    main()