import json
import os
from pathlib import Path

import joblib


def export_classifier(
    model,
    output_directory: str | Path,
    metadata: dict,
) -> tuple[Path, Path]:
    destination = Path(output_directory)
    model_path = destination / "model.joblib"
    metadata_path = destination / "metadata.json"

    if model_path.exists() or metadata_path.exists():
        raise FileExistsError(
            f"Refusing to overwrite an existing model export: {destination}"
        )

    destination.mkdir(parents=True, exist_ok=True)
    temporary_model = destination / ".model.joblib.tmp"
    temporary_metadata = destination / ".metadata.json.tmp"
    try:
        joblib.dump(model, temporary_model)
        temporary_metadata.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary_model, model_path)
        os.replace(temporary_metadata, metadata_path)
    finally:
        temporary_model.unlink(missing_ok=True)
        temporary_metadata.unlink(missing_ok=True)

    return model_path, metadata_path