
import pandas as pd
from pathlib import Path


# Define dataset paths
BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "datasets" / "encoded_features.csv"

OUTPUT_DIR = BASE_DIR / "datasets" / "final"
X_OUTPUT_FILE = OUTPUT_DIR / "X_final.csv"
Y_OUTPUT_FILE = OUTPUT_DIR / "y_final.csv"


def prepare_feature_matrix():

    # Load encoded dataset
    df = pd.read_csv(INPUT_FILE)

    print("Loaded dataset shape:", df.shape)

    # Separate target variable
    # Remove exact duplicate records
    df = df.drop_duplicates().reset_index(drop=True)

# Separate target variable
    target_column = "temperature_excursion"

    y = df[target_column]

# Remove target and timestamp from input features
    X = df.drop(columns=[target_column, "recorded_at"])

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save final feature matrix and target
    X.to_csv(X_OUTPUT_FILE, index=False)
    y.to_frame().to_csv(Y_OUTPUT_FILE, index=False)

    print("\nFinal feature matrix prepared successfully!")

    print("\nFeature matrix shape:", X.shape)
    print("Target shape:", y.shape)

    print("\nFeature columns:")
    print(X.columns.tolist())

    print("\nTarget distribution:")
    print(y.value_counts())


if __name__ == "__main__":
    prepare_feature_matrix()
