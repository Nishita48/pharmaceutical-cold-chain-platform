
import pandas as pd

from pathlib import Path


# Define dataset paths
BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "datasets" / "time_features.csv"
OUTPUT_FILE = BASE_DIR / "datasets" / "encoded_features.csv"


def encode_categorical_features():

    # Load the time-feature dataset
    df = pd.read_csv(INPUT_FILE)

    print("Original dataset shape:", df.shape)

    # One-hot encode medicine_name
    df = pd.get_dummies(
        df,
        columns=["medicine_name"],
        prefix="medicine",
        dtype=int
    )

    # Remove columns that should not be model inputs
    # temperature_range_status directly reveals the target
    df = df.drop(columns=["temperature_range_status"])

    # Save encoded dataset
    df.to_csv(OUTPUT_FILE, index=False)

    print("\nCategorical encoding completed successfully!")
    print("Encoded dataset shape:", df.shape)

    print("\nEncoded medicine columns:")
    print([col for col in df.columns if col.startswith("medicine_")])

    print("\nFinal columns:")
    print(df.columns.tolist())


if __name__ == "__main__":
    encode_categorical_features()
