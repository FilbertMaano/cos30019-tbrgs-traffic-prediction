"""
models.py
---------
Implements three deep learning models for traffic flow prediction:

1. LSTM     — Long Short-Term Memory (required by spec)
2. GRU      — Gated Recurrent Unit (required by spec)
3. CNN-LSTM — Convolutional + LSTM hybrid (third model, team's choice)

All models:
  - Input shape:  (look_back, 1)  — sequence of past traffic flows
  - Output:       single value    — predicted next traffic flow (normalised)
  - Loss:         Mean Squared Error (MSE)
  - Metric:       Mean Absolute Error (MAE)

Usage:
    python3 models.py
    (trains all 3, saves to saved_models/, prints comparison table)
"""

import os
import numpy as np
import pickle
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for saving plots
import matplotlib.pyplot as plt

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"  # suppress TF info messages

import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import (LSTM, GRU, Dense, Dropout,
                                     Conv1D, MaxPooling1D)
from tensorflow.keras import Input
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint
from sklearn.metrics import mean_squared_error, mean_absolute_error

from data_pipeline import prepare_data, inverse_transform

# ── Config ────────────────────────────────────────────────────────────────────
# Path to dataset — same folder as this script
DATA_FILE  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data/Scats Data October 2006.xls")
MODEL_DIR  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saved_models")
LOOK_BACK  = 12     # 3 hours of history (12 x 15min)
EPOCHS     = 50
BATCH_SIZE = 32
PATIENCE   = 8      # early stopping patience


def build_lstm(look_back: int = LOOK_BACK) -> tf.keras.Model:
    """
    LSTM Model for traffic flow prediction.

    Architecture:
      LSTM(64) -> Dropout(0.2) -> LSTM(32) -> Dropout(0.2) -> Dense(16) -> Dense(1)

    Two stacked LSTM layers capture both short-term fluctuations (first layer)
    and longer-term temporal patterns (second layer).
    Dropout prevents overfitting on the small dataset.
    """
    model = Sequential([
        Input(shape=(look_back, 1)),
        LSTM(64, return_sequences=True),
        Dropout(0.2),
        LSTM(32, return_sequences=False),
        Dropout(0.2),
        Dense(16, activation="relu"),
        Dense(1)
    ], name="LSTM_Model")
    model.compile(optimizer="adam", loss="mse", metrics=["mae"])
    return model


def build_gru(look_back: int = LOOK_BACK) -> tf.keras.Model:
    """
    GRU Model for traffic flow prediction.

    Architecture:
      GRU(64) -> Dropout(0.2) -> GRU(32) -> Dropout(0.2) -> Dense(16) -> Dense(1)

    GRU uses fewer parameters than LSTM (no separate cell state),
    making it faster to train while achieving similar accuracy.
    """
    model = Sequential([
        Input(shape=(look_back, 1)),
        GRU(64, return_sequences=True),
        Dropout(0.2),
        GRU(32, return_sequences=False),
        Dropout(0.2),
        Dense(16, activation="relu"),
        Dense(1)
    ], name="GRU_Model")
    model.compile(optimizer="adam", loss="mse", metrics=["mae"])
    return model


def build_cnn_lstm(look_back: int = LOOK_BACK) -> tf.keras.Model:
    """
    CNN-LSTM Hybrid Model for traffic flow prediction (third model).

    Architecture:
      Conv1D(32) -> Conv1D(64) -> MaxPooling1D -> LSTM(50) -> Dropout(0.2) -> Dense(1)

    The CNN layers act as a feature extractor, learning local patterns
    in the traffic sequence (e.g. rush-hour ramps). The LSTM then models
    temporal dependencies in the extracted features.

    This hybrid often outperforms pure LSTM/GRU on traffic data because
    it explicitly captures both local patterns (CNN) and long-range
    temporal dependencies (LSTM).
    """
    model = Sequential([
        Input(shape=(look_back, 1)),
        Conv1D(filters=32, kernel_size=3, activation="relu", padding="same"),
        Conv1D(filters=64, kernel_size=3, activation="relu", padding="same"),
        MaxPooling1D(pool_size=2),
        LSTM(50, return_sequences=False),
        Dropout(0.2),
        Dense(16, activation="relu"),
        Dense(1)
    ], name="CNN_LSTM_Model")
    model.compile(optimizer="adam", loss="mse", metrics=["mae"])
    return model


def train_model(model, X_train, y_train, X_val, y_val, model_name):
    """
    Train a model with early stopping and model checkpointing.

    Returns training history object.
    """
    os.makedirs(MODEL_DIR, exist_ok=True)
    checkpoint_path = os.path.join(MODEL_DIR, f"{model_name}_best.keras")

    callbacks = [
        EarlyStopping(
            monitor="val_loss",
            patience=PATIENCE,
            restore_best_weights=True,
            verbose=1
        ),
        ModelCheckpoint(
            filepath=checkpoint_path,
            monitor="val_loss",
            save_best_only=True,
            verbose=0
        )
    ]

    print(f"\n{'='*50}")
    print(f"Training {model_name}")
    print(f"{'='*50}")
    model.summary()

    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        callbacks=callbacks,
        verbose=1
    )

    print(f"\nDone training {model_name}.")
    return history


def evaluate_model(model, X_test, y_test, scaler, model_name):
    """
    Evaluate model on test set. Returns metrics in original scale.

    Metrics:
      RMSE: Root Mean Squared Error (lower = better)
      MAE:  Mean Absolute Error     (lower = better)
      MAPE: Mean Absolute Percentage Error (lower = better)
    """
    y_pred_scaled = model.predict(X_test, verbose=0).flatten()
    y_pred = inverse_transform(scaler, y_pred_scaled)
    y_true = inverse_transform(scaler, y_test)

    rmse = np.sqrt(mean_squared_error(y_true, y_pred))
    mae  = mean_absolute_error(y_true, y_pred)
    mask = y_true > 0
    mape = np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100

    metrics = {
        "model": model_name,
        "RMSE":  round(float(rmse), 4),
        "MAE":   round(float(mae), 4),
        "MAPE":  round(float(mape), 2)
    }

    print(f"\n{model_name} Test Results:")
    print(f"  RMSE: {rmse:.4f} veh/15min")
    print(f"  MAE:  {mae:.4f} veh/15min")
    print(f"  MAPE: {mape:.2f}%")

    return metrics


def plot_results(histories, predictions, y_test, scaler,
                 save_dir=None):
    """
    Generate and save:
      1. Training & validation loss curves for all models
      2. Predicted vs actual traffic flow for each model
    """
    if save_dir is None:
        save_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plots")
    os.makedirs(save_dir, exist_ok=True)

    # Loss curves
    fig, axes = plt.subplots(1, len(histories), figsize=(5 * len(histories), 4))
    if len(histories) == 1:
        axes = [axes]

    for ax, (name, history) in zip(axes, histories.items()):
        ax.plot(history.history["loss"], label="Train Loss", color="steelblue")
        ax.plot(history.history["val_loss"], label="Val Loss", color="coral")
        ax.set_title(f"{name} — Loss")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("MSE Loss")
        ax.legend()
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(save_dir, "training_loss.png"), dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {os.path.join(save_dir, 'training_loss.png')}")

    # Predictions vs actual
    y_true = inverse_transform(scaler, y_test)
    n_show = min(200, len(y_true))

    fig, axes = plt.subplots(len(predictions), 1, figsize=(12, 4 * len(predictions)))
    if len(predictions) == 1:
        axes = [axes]

    colors = {"LSTM": "steelblue", "GRU": "seagreen", "CNN-LSTM": "darkorange"}

    for ax, (name, y_pred_scaled) in zip(axes, predictions.items()):
        y_pred = inverse_transform(scaler, y_pred_scaled)
        ax.plot(y_true[:n_show], label="Actual", color="black", linewidth=1.5, alpha=0.8)
        ax.plot(y_pred[:n_show], label=f"{name} Predicted",
                color=colors.get(name, "steelblue"), linewidth=1.2, linestyle="--", alpha=0.9)
        ax.set_title(f"{name} — Predicted vs Actual Traffic Flow")
        ax.set_xlabel("Time Step (x 15 min)")
        ax.set_ylabel("Flow (veh/15 min)")
        ax.legend()
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(save_dir, "predictions_vs_actual.png"), dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Saved: {os.path.join(save_dir, 'predictions_vs_actual.png')}")


def save_scaler(scaler, path=None):
    """Save the fitted MinMaxScaler for later use in TBRGS."""
    if path is None:
        path = os.path.join(MODEL_DIR, "scaler.pkl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        pickle.dump(scaler, f)
    print(f"Scaler saved: {path}")


def load_scaler(path=None):
    """Load a previously saved scaler."""
    if path is None:
        path = os.path.join(MODEL_DIR, "scaler.pkl")
    with open(path, "rb") as f:
        return pickle.load(f)


def print_comparison_table(all_metrics):
    """Print a formatted comparison table of all model metrics."""
    print("\n" + "=" * 55)
    print("       MODEL COMPARISON (on test set)")
    print("=" * 55)
    print(f"{'Model':<12} {'RMSE':>10} {'MAE':>10} {'MAPE (%)':>10}")
    print("-" * 55)
    for m in all_metrics:
        print(f"{m['model']:<12} {m['RMSE']:>10.4f} {m['MAE']:>10.4f} {m['MAPE']:>10.2f}")
    print("=" * 55)

    best_rmse = min(all_metrics, key=lambda x: x["RMSE"])
    best_mae  = min(all_metrics, key=lambda x: x["MAE"])
    best_mape = min(all_metrics, key=lambda x: x["MAPE"])
    print(f"\nBest RMSE: {best_rmse['model']} ({best_rmse['RMSE']:.4f})")
    print(f"Best MAE:  {best_mae['model']}  ({best_mae['MAE']:.4f})")
    print(f"Best MAPE: {best_mape['model']} ({best_mape['MAPE']:.2f}%)")


# ── Main training script ──────────────────────────────────────────────────────
if __name__ == "__main__":
    # 1. Prepare data
    X_train, X_val, X_test, y_train, y_val, y_test, scaler = prepare_data(
        DATA_FILE, look_back=LOOK_BACK
    )
    save_scaler(scaler)

    # 2. Build models
    models = {
        "LSTM":     build_lstm(LOOK_BACK),
        "GRU":      build_gru(LOOK_BACK),
        "CNN-LSTM": build_cnn_lstm(LOOK_BACK)
    }

    # 3. Train, evaluate and collect results
    histories   = {}
    predictions = {}
    all_metrics = []

    for name, model in models.items():
        # Train
        history = train_model(model, X_train, y_train, X_val, y_val, name)
        histories[name] = history

        # Save final model
        model_path = os.path.join(MODEL_DIR, f"{name}.keras")
        model.save(model_path)
        print(f"Model saved: {model_path}")

        # Evaluate
        metrics = evaluate_model(model, X_test, y_test, scaler, name)
        all_metrics.append(metrics)

        # Store predictions for plotting
        predictions[name] = model.predict(X_test, verbose=0).flatten()

    # 4. Print comparison table
    print_comparison_table(all_metrics)

    # 5. Generate plots
    plot_results(histories, predictions, y_test, scaler)

    print("\nAll models trained and saved to ./saved_models/")
    print("Plots saved to ./plots/")
    print("\nTo use in TBRGS:")
    print("  from tensorflow.keras.models import load_model")
    print("  from models import load_scaler")
    print("  from data_pipeline import get_all_site_predictions")
    print("  model = load_model('saved_models/LSTM.keras')")
    print("  scaler = load_scaler()")
    print("  flow_dict = get_all_site_predictions(model, scaler)")
    print("  system.update_flows(flow_dict)")
