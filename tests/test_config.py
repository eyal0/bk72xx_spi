"""Run with: python3 -m unittest discover -s tests -p 'test_*.py' (ESPHome installed)."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPONENTS = ROOT / "components"


def esphome_cmd() -> list[str]:
    if path := shutil.which("esphome"):
        return [path]
    return [sys.executable, "-m", "esphome"]


class ConfigTest(unittest.TestCase):
    def validate(self, config: str, valid: bool, message: str = "") -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.yaml"
            path.write_text(config, encoding="utf-8")
            env = {**os.environ, "ESPHOME_DATA_DIR": str(Path(tmp) / ".esphome")}
            result = subprocess.run(
                [*esphome_cmd(), "config", str(path)],
                capture_output=True,
                text=True,
                timeout=60,
                env=env,
            )
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode == 0, valid, output)
            if message:
                self.assertIn(message, output)

    def make_config(
        self,
        platform_block: str,
        component_block: str = "bk72xx_spi:\n  id: spi_bus\n",
    ) -> str:
        return (
            "esphome:\n"
            "  name: bk72xx-spi-config-test\n"
            f"{platform_block}"
            "external_components:\n"
            "  - source:\n"
            "      type: local\n"
            f"      path: {COMPONENTS}\n"
            "    components: [bk72xx_spi]\n"
            "logger:\n"
            f"{component_block}"
        )

    def test_compile_configs_valid(self) -> None:
        for name in ("bk7238.yaml", "bk7231n.yaml"):
            with self.subTest(config=name):
                config = (ROOT / "tests" / name).read_text(encoding="utf-8").replace(
                    "path: ../components",
                    f"path: {COMPONENTS}",
                )
                self.validate(config, True)

    def test_supported_families_accepted(self) -> None:
        for family, board in (("BK7238", "t1-u"), ("BK7231N", "cbu")):
            with self.subTest(family=family, board=board):
                self.validate(self.make_config(f"bk72xx:\n  board: {board}\n"), True)

    def test_default_id_generated(self) -> None:
        self.validate(
            self.make_config("bk72xx:\n  board: t1-u\n", "bk72xx_spi: {}\n"),
            True,
        )

    def test_bk7231t_rejected(self) -> None:
        self.validate(
            self.make_config("bk72xx:\n  board: wb2s\n"),
            False,
            "only available on BK7238, BK7231N",
        )

    def test_other_libretiny_family_rejected(self) -> None:
        self.validate(
            self.make_config("rtl87xx:\n  board: wr3\n"),
            False,
            "only available on BK7238, BK7231N",
        )

    def test_non_libretiny_platform_rejected(self) -> None:
        self.validate(
            self.make_config("esp32:\n  board: esp32dev\n"),
            False,
            "requires component libretiny",
        )

    def test_unknown_option_rejected(self) -> None:
        self.validate(
            self.make_config(
                "bk72xx:\n  board: t1-u\n",
                "bk72xx_spi:\n  id: spi_bus\n  unknown_option: true\n",
            ),
            False,
            "invalid option",
        )


if __name__ == "__main__":
    unittest.main()
