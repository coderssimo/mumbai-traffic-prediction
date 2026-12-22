import yaml

from src.database import ROOT


def load_roads():
    with open(ROOT / "config" / "roads.yaml") as f:
        return yaml.safe_load(f)["roads"]
