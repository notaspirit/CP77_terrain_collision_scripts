from PIL import Image
import numpy as np

import write_Phyx_HeightField as PhysXWriter

filePath = "heightmap_low.png"

def main():
    print("Generating height field from image...")
    img = Image.open(filePath).convert("L")  # Convert to grayscale
    rows, colums = img.size
    pixel_array = np.array(img)

    hf = {
        "rows": rows,
        "columns": colums,
        "row_limit": rows - 2.0,
        "col_limit": colums - 2.0,
        "nb_columns": colums,
        "thickness": -1.0,
        "convex_edge_threshold": 0.0,
        "flags": 1,
        "format": 1,
        "min_max_bounds": {
            "min": {"x": 0.0, "y": 0.0, "z": 0.0},
            "max": {"x": rows - 1, "y": 32767.0, "z": colums - 1},
        },
        "sample_stride": 4,
        "nb_samples": rows * colums,
        "min_height": 0.0,
        "max_height": 32767.0,
        "samples": [],
    }

    for r in range(rows):
        for c in range(colums):
            height = int((pixel_array[c, r] / 255.0) * 32767)
            hf["samples"].append(
                {
                    "height": height,
                    "material_index_0": 0,
                    "material_index_1": 0,
                }
            )

    print("Writing height field to binary...")
    hfbase64str = PhysXWriter.PhysX.save(hf)

    with open(filePath.replace(".png", ".txt"), "w") as f:
        f.write(hfbase64str)
    print("Height field base64 string written to generated_heightfield_base64.txt")

if __name__ == "__main__":
    main()