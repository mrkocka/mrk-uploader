from pathlib import Path


APP_NAME = "mrk-uploader"


def get_project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def get_database_path() -> Path:
    return get_project_root() / "servers.db"


def get_asset_path(filename: str) -> Path:
    project_asset = get_project_root() / "assets" / filename
    if project_asset.exists():
        return project_asset
    return Path(filename)
