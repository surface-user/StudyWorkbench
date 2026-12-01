import shutil
import subprocess
import sys
from pathlib import Path


def test_first_release_and_incrementing_tag_versions(tmp_path):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    script = Path(__file__).parents[2] / "scripts/release.py"
    shutil.copyfile(script, scripts / script.name)
    pubspec = tmp_path / "pubspec.yaml"

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    def prepare(*args, expected=0):
        result = subprocess.run(
            [sys.executable, str(scripts / script.name), "prepare", *args],
            cwd=tmp_path, text=True, capture_output=True,
        )
        assert result.returncode == expected, result.stderr
        return result.stdout

    pubspec.write_text("version: 1.0.0+1\n", encoding="utf-8")
    git("init")
    assert "v1.0.0" in prepare()
    git("add", "pubspec.yaml")
    git("-c", "user.name=Fixture", "-c", "user.email=fixture@local.invalid",
        "commit", "-m", "Record first release")
    git("tag", "v1.0.0")

    prepare(expected=1)
    assert "1.0.1+2" in prepare("--bump", "patch")
    assert "1.1.0+2" in prepare("--bump", "minor")
    assert "2.0.0+2" in prepare("--bump", "major")
    pubspec.write_text("version: 2.0.0+1\n", encoding="utf-8")
    prepare(expected=1)
    pubspec.write_text("version: 1.0.0+2\n", encoding="utf-8")
    prepare(expected=1)
