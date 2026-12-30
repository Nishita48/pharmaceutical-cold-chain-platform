
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = PROJECT_ROOT / "ml" / "datasets" / "future_breach_features.csv"
OUTPUT_DIR = PROJECT_ROOT / "ml" / "datasets" / "prepared_future"

TARGET_COLUMN = "future_temperature_breach"
GROUP_COLUMN = "shipment_code"

TEST_SIZE = 0.20
RANDOM_STATE = 42


def load_dataset():
    print("Loading future breach feature dataset...")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

    df = pd.read_csv(INPUT_FILE)

    required_columns = {TARGET_COLUMN, GROUP_COLUMN}
    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {sorted(missing_columns)}"
        )

    if df[[TARGET_COLUMN, GROUP_COLUMN]].isnull().any().any():
        raise ValueError("Target or shipment grouping column contains missing values.")

    print(f"Dataset loaded: {df.shape}")
    return df


def split_by_shipment(df):
    print("\nSplitting data by shipment...")

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE
    )

    train_indices, test_indices = next(
        splitter.split(
            df,
            df[TARGET_COLUMN],
            groups=df[GROUP_COLUMN]
        )
    )

    train_df = df.iloc[train_indices].copy()
    test_df = df.iloc[test_indices].copy()

    return train_df, test_df


def validate_split(train_df, test_df):
    print("\nValidating dataset split...")

    train_shipments = set(train_df[GROUP_COLUMN].unique())
    test_shipments = set(test_df[GROUP_COLUMN].unique())

    overlapping_shipments = train_shipments.intersection(test_shipments)

    if overlapping_shipments:
        raise ValueError(
            f"Shipment leakage detected: {overlapping_shipments}"
        )

    if train_df[TARGET_COLUMN].nunique() < 2:
        raise ValueError("Training dataset must contain both target classes.")

    if test_df[TARGET_COLUMN].nunique() < 2:
        raise ValueError("Testing dataset must contain both target classes.")

    print("No shipment overlap detected.")
    print("Both datasets contain normal and breach samples.")


def save_datasets(train_df, test_df):
    print("\nPreparing model datasets...")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    X_train = train_df.drop(columns=[TARGET_COLUMN, GROUP_COLUMN])
    y_train = train_df[[TARGET_COLUMN]]

    X_test = test_df.drop(columns=[TARGET_COLUMN, GROUP_COLUMN])
    y_test = test_df[[TARGET_COLUMN]]

    # Preserve shipment IDs separately for group-aware validation.
    groups_train = train_df[[GROUP_COLUMN]]
    groups_test = test_df[[GROUP_COLUMN]]

    X_train.to_csv(OUTPUT_DIR / "X_train.csv", index=False)
    X_test.to_csv(OUTPUT_DIR / "X_test.csv", index=False)
    y_train.to_csv(OUTPUT_DIR / "y_train.csv", index=False)
    y_test.to_csv(OUTPUT_DIR / "y_test.csv", index=False)

    groups_train.to_csv(OUTPUT_DIR / "groups_train.csv", index=False)
    groups_test.to_csv(OUTPUT_DIR / "groups_test.csv", index=False)

    print("Saved dataset files:")
    for filename in [
        "X_train.csv",
        "X_test.csv",
        "y_train.csv",
        "y_test.csv",
        "groups_train.csv",
        "groups_test.csv",
    ]:
        print(f"  - {filename}")


def display_summary(train_df, test_df):
    print("\n" + "=" * 50)
    print("SHIPMENT-GROUPED DATASET SUMMARY")
    print("=" * 50)

    print(f"\nTraining shipments: {train_df[GROUP_COLUMN].nunique()}")
    print(f"Training readings: {len(train_df)}")
    print("Training target distribution:")
    print(train_df[TARGET_COLUMN].value_counts().sort_index())

    print(f"\nTesting shipments: {test_df[GROUP_COLUMN].nunique()}")
    print(f"Testing readings: {len(test_df)}")
    print("Testing target distribution:")
    print(test_df[TARGET_COLUMN].value_counts().sort_index())

    print("\nDataset split completed successfully.")


def main():
    df = load_dataset()

    train_df, test_df = split_by_shipment(df)

    validate_split(train_df, test_df)

    save_datasets(train_df, test_df)

    display_summary(train_df, test_df)


if __name__ == "__main__":
    main()
