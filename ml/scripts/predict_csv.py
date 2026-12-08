from __future__ import annotations

import argparse
import json

from inference.predictor import GaitPredictor


def main():
    parser = argparse.ArgumentParser(
        description="Predict gait identity from a six-channel sensor CSV."
    )
    parser.add_argument("csv_path")
    parser.add_argument("--artifacts", default="artifacts")
    arguments = parser.parse_args()

    predictor = GaitPredictor.from_artifacts(arguments.artifacts)
    results = predictor.predict_csv(arguments.csv_path)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
