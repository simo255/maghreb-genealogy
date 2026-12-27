"""Optional printed-text smoke test on Windows, using local language files."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

from engine.access import extract

with TemporaryDirectory() as d:
    for lang, text in [
        ("fra", "Registre de naissance"),
        ("spa", "Acta de nacimiento"),
        ("ara", "محمد بن علي"),
    ]:
        img = Image.new("RGB", (960, 160), "white")
        draw = ImageDraw.Draw(img)
        font = ImageFont.truetype("arial.ttf", 68, layout_engine=ImageFont.Layout.BASIC)
        draw.text((20, 24), text, font=font, fill="black")
        if lang == "ara":
            # Let Windows shape Arabic on systems with no libraqm in Pillow.
            subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-Command",
                    """
                Add-Type -AssemblyName System.Drawing
                $b=[Drawing.Bitmap]::new(720,150)
                $g=[Drawing.Graphics]::FromImage($b)
                $g.Clear([drawing.color]::White)
                $g.DrawString('محمد بن علي',[Drawing.Font]::new('Arial',45),[Drawing.Brushes]::Black,20,15)
                $b.Save("$pwd/shaped.png")
                $g.Dispose()
                $b.Dispose()
            """,
                ],
                cwd=d,
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            img = Image.open(Path(d) / "shaped.png").convert("RGB")
        for ext in ("png", "pdf"):
            f = Path(d) / ("demo." + ext)
            img.save(f)
            actual = extract(f, True, lang, 7)[0].strip()
            print(lang, ext, repr(actual), actual == text)
