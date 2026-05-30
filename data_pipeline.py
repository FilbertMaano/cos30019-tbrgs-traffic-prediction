"""
data_pipeline.py
----------------
Loads and preprocesses the SCATS traffic dataset for ML model training.

What this does:
1. Loads data/Scats Data October 2006.xls
2. Reshapes from wide format (V00-V95 columns) into a time series
3. Creates sliding-window sequences for LSTM/GRU input
4. Splits into train/validation/test sets
5. Normalises with MinMaxScaler

Data format:
  Input (X):  sequences of LOOK_BACK time steps of traffic flow
  Target (y): the next time step's traffic flow

Example:
  LOOK_BACK = 12  (12 x 15min = 3 hours of history)
  X[i] = [flow_t-11, flow_t-10, ..., flow_t]   shape: (12, 1)
  y[i] = flow_t+1
"""

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
import pickle
import os

# ── Config ────────────────────────────────────────────────────────────────────
LOOK_BACK   = 12    # number of past time steps used to predict the next one
                    # 12 x 15min = 3 hours of history
TRAIN_RATIO = 0.7   # 70% training
VAL_RATIO   = 0.15  # 15% validation
TEST_RATIO  = 0.15  # 15% test

# Path to dataset — same folder as this script
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data/Scats Data October 2006.xls")


def load_and_reshape(filepath: str) -> pd.DataFrame:
    """
    Load the SCATS Excel file and reshape from wide format to time series.

    Input format:
        Each row = one SCATS site on one day
        Columns V00-V95 = traffic count per 15-min slot

    Output format:
        Columns: site_id, datetime, flow (vehicles per 15 mins)
    """
    df = pd.read_excel(filepath, engine="xlrd", sheet_name="Data", header=1)
    df = df.rename(columns={
        "SCATS Number": "site_id",
        "Date": "date"
    })
    df = df.dropna(subset=["site_id"])
    df["site_id"] = df["site_id"].astype(int)

    v_cols = [c for c in df.columns
              if str(c).startswith("V") and str(c)[1:].isdigit()]

    records = []
    for _, row in df.iterrows():
        site_id = int(row["site_id"])
        date = pd.to_datetime(row["date"])
        base_date = date.replace(hour=0, minute=0, second=0)
        for slot_num, col in enumerate(v_cols):
            dt = base_date + pd.Timedelta(minutes=slot_num * 15)
            flow = row[col]
            if pd.notna(flow):
                records.append({
                    "site_id": site_id,
                    "datetime": dt,
                    "slot": slot_num,
                    "flow": float(flow)
                })

    result = pd.DataFrame(records)
    result = result.sort_values(["site_id", "datetime"]).reset_index(drop=True)
    return result


def create_sequences(flow_series: np.ndarray, look_back: int = LOOK_BACK):
    """
    Create sliding window sequences from a 1D flow time series.

    Args:
        flow_series: 1D array of normalised flow values
        look_back:   number of past steps to use as input

    Returns:
        X: shape (n_samples, look_back, 1)
        y: shape (n_samples,)
    """
    X, y = [], []
    for i in range(len(flow_series) - look_back):
        X.append(flow_series[i: i + look_back])
        y.append(flow_series[i + look_back])
    return np.array(X).reshape(-1, look_back, 1), np.array(y)


def prepare_data(filepath: str = None,
                 look_back: int = LOOK_BACK,
                 site_id: int = None):
    """
    Full pipeline: load -> reshape -> normalise -> create sequences -> split.

    Args:
        filepath:  path to data/Scats Data October 2006.xls (defaults to same folder)
        look_back: sequence length (default 12 = 3 hours)
        site_id:   if given, use only this site; if None, use all sites combined

    Returns:
        X_train, X_val, X_test: input sequences
        y_train, y_val, y_test: target values
        scaler: fitted MinMaxScaler (needed to inverse-transform predictions)
    """
    if filepath is None:
        filepath = DATA_FILE

    print(f"Loading data from {os.path.basename(filepath)}...")
    ts = load_and_reshape(filepath)

    if site_id is not None:
        ts = ts[ts["site_id"] == site_id].copy()
        print(f"Using site {site_id}: {len(ts)} timesteps")
    else:
        # Aggregate across all sites: average flow per time slot
        ts = ts.groupby("datetime")["flow"].mean().reset_index()
        ts = ts.sort_values("datetime")
        print(f"Using all sites (averaged): {len(ts)} timesteps")

    flow = ts["flow"].values.astype(float)

    # Normalise to [0, 1]
    scaler = MinMaxScaler(feature_range=(0, 1))
    flow_scaled = scaler.fit_transform(flow.reshape(-1, 1)).flatten()

    # Create sequences
    X, y = create_sequences(flow_scaled, look_back)
    print(f"Sequences created: {X.shape[0]} samples (look_back={look_back})")

    # Split
    n = len(X)
    train_end = int(n * TRAIN_RATIO)
    val_end   = int(n * (TRAIN_RATIO + VAL_RATIO))

    X_train = X[:train_end]
    y_train = y[:train_end]
    X_val   = X[train_end:val_end]
    y_val   = y[train_end:val_end]
    X_test  = X[val_end:]
    y_test  = y[val_end:]

    print(f"Split — Train: {len(X_train)}, Val: {len(X_val)}, Test: {len(X_test)}")
    return X_train, X_val, X_test, y_train, y_val, y_test, scaler


def inverse_transform(scaler: MinMaxScaler, values: np.ndarray) -> np.ndarray:
    """Convert normalised predictions back to original veh/15min scale."""
    return scaler.inverse_transform(values.reshape(-1, 1)).flatten()


def predict_for_site(model, scaler, ts, site_id, look_back=LOOK_BACK):
    """
    Predict next traffic flow for a given site.
    Returns {site_id: predicted_flow_veh_per_hour}.
    """
    site_ts = ts[ts["site_id"] == site_id]["flow"].values.astype(float)
    if len(site_ts) < look_back:
        return {}
    last_seq = site_ts[-look_back:]
    last_seq_scaled = scaler.transform(last_seq.reshape(-1, 1)).flatten()
    X_pred = last_seq_scaled.reshape(1, look_back, 1)
    pred_scaled = model.predict(X_pred, verbose=0)[0][0]
    pred_flow_15min = scaler.inverse_transform([[pred_scaled]])[0][0]
    return {site_id: max(0.0, pred_flow_15min * 4)}


def get_all_site_predictions(model, scaler, filepath=None, look_back=LOOK_BACK):
    """
    Run predictions for ALL 40 SCATS sites.
    Returns dict {site_id: predicted_flow_veh_per_hour} ready for TBRGS.
    """
    if filepath is None:
        filepath = DATA_FILE
    ts = load_and_reshape(filepath)
    predictions = {}
    for site_id in ts["site_id"].unique():
        result = predict_for_site(model, scaler, ts, int(site_id), look_back)
        predictions.update(result)
    return predictions


if __name__ == "__main__":
    X_train, X_val, X_test, y_train, y_val, y_test, scaler = prepare_data()
    print(f"\nX_train shape: {X_train.shape}")
    print(f"y_train shape: {y_train.shape}")
    print(f"Sample y_train (original): {inverse_transform(scaler, y_train[:5])}")
