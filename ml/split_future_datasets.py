
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit


PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    PROJECT_ROOT
    / "ml"
    / "datasets"
    / "future_breach_features.csv"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "ml"
    / "datasets"
    / "prepared_future"
)

TARGET_COLUMN = "future_temperature_breach"
GROUP_COLUMN = "shipment_code"

TEST_SIZE = 0.20
RANDOM_STATE = 42


def load_dataset():
    """Load the labelled feature dataset."""

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Feature dataset not found: {INPUT_FILE}"
        )

    df = pd.read_csv(INPUT_FILE)

    required_columns = [
        TARGET_COLUMN,
        GROUP_COLUMN,
    ]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Required column missing: {column}"
            )

    if df.isnull().any().any():
        raise ValueError(
            "Dataset contains missing values."
        )

    return df


def split_by_shipment(df):
    """Split the dataset while keeping shipments together."""

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE
    )

    train_indices, test_indices = next(
        splitter.split(
            df,
            y=df[TARGET_COLUMN],
            groups=df[GROUP_COLUMN]
        )
    )

    train_df = df.iloc[train_indices].copy()
    test_df = df.iloc[test_indices].copy()

    return train_df, test_df


def validate_split(train_df, test_df):
    """Verify that the shipment groups do not overlap."""

    train_shipments = set(
        train_df[GROUP_COLUMN].unique()
    )

    test_shipments = set(
        test_df[GROUP_COLUMN].unique()
    )

    overlap = train_shipments.intersection(
        test_shipments
    )

    if overlap:
        raise ValueError(
            f"Shipment leakage detected: {overlap}"
        )

    if train_df[TARGET_COLUMN].nunique() < 2:
        raise ValueError(
            "Training data must contain both target classes."
        )

    if test_df[TARGET_COLUMN].nunique() < 2:
        raise ValueError(
            "Testing data must contain both target classes."
        )

    return train_shipments, test_shipments


def save_datasets(train_df, test_df):
    """Save features and target columns separately."""

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    X_train = train_df.drop(
        columns=[TARGET_COLUMN, GROUP_COLUMN]
    )

    y_train = train_df[TARGET_COLUMN]

    X_test = test_df.drop(
        columns=[TARGET_COLUMN, GROUP_COLUMN]
    )

    y_test = test_df[TARGET_COLUMN]

    X_train.to_csv(
        OUTPUT_DIR / "X_train.csv",
        index=False
    )

    X_test.to_csv(
        OUTPUT_DIR / "X_test.csv",
        index=False
    )

    y_train.to_frame().to_csv(
        OUTPUT_DIR / "y_train.csv",
        index=False
    )

    y_test.to_frame().to_csv(
        OUTPUT_DIR / "y_test.csv",
        index=False
    )

    return X_train, X_test, y_train, y_test


def print_split_summary(
    train_df,
    test_df,
    train_shipments,
    test_shipments
):
    """Display the split results and target distributions."""

    print("\nDATASET SPLITTING COMPLETED")
    print("=" * 55)

    print("\nTraining dataset:")
    print("Shipments:", len(train_shipments))
    print("Readings:", len(train_df))
    print(
        "Target distribution:\n",
        train_df[TARGET_COLUMN].value_counts().sort_index()
    )

    print("\nTesting dataset:")
    print("Shipments:", len(test_shipments))
    print("Readings:", len(test_df))
    print(
        "Target distribution:\n",
        test_df[TARGET_COLUMN].value_counts().sort_index()
    )

    print("\nValidation:")
    print(
        "Overlapping shipments:",
        len(train_shipments.intersection(test_shipments))
    )

    print(
        "Training percentage:",
        round(len(train_df) / (len(train_df) + len(test_df)) * 100, 2),
        "%"
    )

    print(
        "Testing percentage:",
        round(len(test_df) / (len(train_df) + len(test_df)) * 100, 2),
        "%"
    )

    print("\nOutput directory:", OUTPUT_DIR)


def main():
    """Execute the shipment-grouped dataset splitting pipeline."""

    print("=" * 55)
    print("SHIPMENT-GROUPED DATASET SPLITTING")
    print("=" * 55)

    df = load_dataset()

    print("\nInput shape:", df.shape)
    print(
        "Total shipments:",
        df[GROUP_COLUMN].nunique()
    )

    train_df, test_df = split_by_shipment(df)

    train_shipments, test_shipments = validate_split(
        train_df,
        test_df
    )

    save_datasets(train_df, test_df)

    print_split_summary(
        train_df,
        test_df,
        train_shipments,
        test_shipments
    )


if __name__ == "__main__":
    main()
