import os
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class BrandConfig:
    is_winx: bool
    app_name: str
    binary_name: str
    subtitle: str
    accent_color: str


def get_brand() -> BrandConfig:
    is_winx = "--winx" in sys.argv or os.environ.get("PACSTORE_WINX") == "1"
    if is_winx:
        return BrandConfig(
            is_winx=True,
            app_name="WinX Store",
            binary_name="winx-store",
            subtitle="WinX OS Software Center",
            accent_color="#3daee9",
        )
    return BrandConfig(
        is_winx=False,
        app_name="PacStore",
        binary_name="pacstore",
        subtitle="Arch Linux Package & AUR Manager",
        accent_color="#3daee9",
    )
