from typing import Literal

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt


def generate_color_map(strings: list[str], scale: str | Literal["custom"] = "Pastel2"):
    """
    Assigns each unique string a color from the palette, in sorted order.
    No hashing → deterministic, order of input list doesn't matter.

    Args:
        strings (list[str]): List of strings.
        scale (str): Matplotlib colormap name.

    Returns:
        dict[str, str]: Mapping of strings to hex colors.
    """
    unique_strings = sorted(set(strings))

    if scale == "custom":
        palette = [
            "#00616599",
            "#CE108A99",
            "#0098A199",
            "#F6A80099",
            "#00549F99",
            "#6f2b4b99",
            "#8EBAE599",
            "#00008099",
            "#007e5699",
            "#005d4c99",
            "#a1dfd799",
            "#cd00cd99",
            "#28713e99",
            "#701f2999",
            "#5d214199",
            "#00ffff99",
            "#39ff1499",
            "#80008099",
            "#005f6a99",
            "#76e1e099",
            "#f5ff0099",
        ]
    else:
        cmap = plt.get_cmap(scale, len(unique_strings))
        palette = [mcolors.to_hex(cmap(i)) for i in range(len(unique_strings))]

    return {s: palette[i % len(palette)] for i, s in enumerate(unique_strings)}
