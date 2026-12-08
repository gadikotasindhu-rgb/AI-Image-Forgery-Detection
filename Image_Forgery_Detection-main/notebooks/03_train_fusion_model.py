"""
Train and evaluate an experimental fusion model using CASIA 2.0.

The existing models/fusion_model.pkl is NOT overwritten.
The experimental model is saved separately.
"""

import os
import sys
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
)

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from backend.preprocessing import preprocess, load_image
from backend.techniques import ela, noise, splicing_cnn
from backend.fusion_model import train_fusion, FEATURE_ORDER

AU_DIR = "data/raw/CASIA2/Au"
TP_DIR = "data/raw/CASIA2/Tp"

IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png", ".bmp",
    ".tif", ".tiff", ".webp"
}


def collect_scores():
    model = splicing_cnn.load_model()
    rows, labels = [], []

    for label, folder in [(0, AU_DIR), (1, TP_DIR)]:
        if not os.path.isdir(folder):
            print(f"Missing folder: {folder}")
            continue

        for fname in sorted(os.listdir(folder)):
            if os.path.splitext(fname)[1].lower() not in IMAGE_EXTS:
                continue

            path = os.path.join(folder, fname)

            try:
                img = load_image(path)
                arr = preprocess(img)

                cnn_score = splicing_cnn.predict(model, arr)
                ela_s = ela.ela_score(img)
                noise_s = noise.noise_score(img)

                rows.append([cnn_score, ela_s, noise_s])
                labels.append(label)

            except Exception as exc:
                print(f"Skipping {path}: {exc}")

    return (
        np.asarray(rows, dtype=np.float32),
        np.asarray(labels, dtype=np.int64),
    )


def main():
    X, y = collect_scores()

    if len(X) == 0:
        print("No data found. Check AU_DIR and TP_DIR.")
        return

    if len(np.unique(y)) < 2:
        print("Both authentic and tampered images are required.")
        return

    print(f"Collected {len(X)} samples.")
    print(f"Feature order: {FEATURE_ORDER}")

    X_train, X_val, y_train, y_val = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    # Save separately; do not overwrite the existing fusion model.
    experiment_path = "models/fusion_model_experiment.pkl"

    clf = train_fusion(
        X_train,
        y_train,
        out_path=experiment_path,
    )

    y_pred = clf.predict(X_val)

    print("\nPreliminary fusion validation results")
    print(f"Accuracy: {accuracy_score(y_val, y_pred):.4f}")

    print("\nConfusion matrix:")
    print(confusion_matrix(y_val, y_pred))

    print("\nClassification report:")
    print(
        classification_report(
            y_val,
            y_pred,
            labels=[0, 1],
            target_names=["Authentic", "Tampered"],
            zero_division=0,
        )
    )

    print(f"\nExperimental model saved to {experiment_path}")
    print("The original fusion_model.pkl was not overwritten.")
    print(
        "Note: this is preliminary evaluation because the CNN "
        "was trained using images from the same dataset."
    )


if __name__ == "__main__":
    main()