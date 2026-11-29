"""Register the team's two mutation operators with Cosmic Ray.

Run once inside the container after Cosmic Ray is installed:
    python /tmp/mutation/install_team_operators.py

It copies team_operators.py into site-packages and writes the small metadata
folder that tells Cosmic Ray where to find the operators (no internet needed).
"""
import pathlib
import shutil
import site

here = pathlib.Path(__file__).resolve().parent
target = pathlib.Path(site.getsitepackages()[0])

shutil.copy(here / "team_operators.py", target / "team_operators.py")
meta = target / "team_operators-0.1.dist-info"
meta.mkdir(exist_ok=True)
(meta / "METADATA").write_text(
    "Metadata-Version: 2.1\nName: team-operators\nVersion: 0.1\n"
)
(meta / "entry_points.txt").write_text(
    "[cosmic_ray.operator_providers]\nteam = team_operators:Provider\n"
)
(meta / "INSTALLER").write_text("manual\n")
print("installed:", target / "team_operators.py")
