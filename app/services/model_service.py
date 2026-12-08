import sys
from pathlib import Path

from flask import current_app


def get_gait_predictor():
    predictor = current_app.extensions.get("gait_predictor")
    if predictor is not None:
        return predictor

    project_root = Path(current_app.root_path).parent
    ml_root = str(project_root / "ml")
    artifact_directory = Path(current_app.config["GAIT_ARTIFACT_DIR"])
    if not artifact_directory.is_absolute():
        artifact_directory = project_root / artifact_directory
    required_artifacts = (
        artifact_directory / "gait_identification.keras",
        artifact_directory / "preprocessing.json",
    )
    if not all(path.is_file() for path in required_artifacts):
        raise FileNotFoundError(f"Model artifacts not found in {artifact_directory}")

    if ml_root not in sys.path:
        sys.path.insert(0, ml_root)

    from inference.predictor import GaitPredictor

    predictor = GaitPredictor.from_artifacts(artifact_directory)
    current_app.extensions["gait_predictor"] = predictor
    return predictor