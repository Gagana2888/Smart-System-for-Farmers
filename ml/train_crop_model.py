"""Train, evaluate, and save the Random Forest crop recommendation model."""

from pathlib import Path
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = PROJECT_ROOT / "data" / "Crop_recommendation.csv"
MODEL_OUTPUT_PATH = PROJECT_ROOT / "ml" / "models" / "crop_model.pkl"


def train_and_save_model(
    dataset_path: Path = DATASET_PATH,
    output_path: Path = MODEL_OUTPUT_PATH,
) -> dict:
    """Compare candidate classifiers and save the trained RandomForestClassifier."""
    df = pd.read_csv(dataset_path)
    X = df.drop("label", axis=1)
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    models = {
        "Random Forest": RandomForestClassifier(n_estimators=100, random_state=42),
        "Decision Tree": DecisionTreeClassifier(random_state=42),
        "KNN": KNeighborsClassifier(),
        "SVM": SVC(),
        "Naive Bayes": GaussianNB(),
    }

    comparison = {}
    trained_rf = None

    print("\n--- Model Comparison ---")
    for name, clf in models.items():
        clf.fit(X_train, y_train)
        predictions = clf.predict(X_test)
        acc = accuracy_score(y_test, predictions)
        comparison[name] = round(float(acc), 4)
        print(f"{name}: {acc:.4f}")
        if name == "Random Forest":
            trained_rf = clf

    # Verify with sample input using DataFrame column names
    sample = pd.DataFrame(
        [[90, 42, 43, 21.0, 82.0, 6.5, 203.0]],
        columns=X.columns,
    )
    sample_prediction = trained_rf.predict(sample)[0]
    print("\nSelected Model: Random Forest")
    print("Random Forest Accuracy:", comparison["Random Forest"])
    print("\nClassification Report (Random Forest):")
    print(classification_report(y_test, trained_rf.predict(X_test)))
    print("Sample Prediction:", sample_prediction)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(trained_rf, output_path)
    print(f"\nRandom Forest model saved successfully to {output_path}!")

    return {
        "selected_model": "Random Forest",
        "accuracy": comparison["Random Forest"],
        "comparison": comparison,
        "output_path": str(output_path),
    }


if __name__ == "__main__":
    train_and_save_model()
