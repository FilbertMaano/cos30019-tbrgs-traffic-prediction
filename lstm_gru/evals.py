from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    explained_variance_score,
)

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import joblib


# plot actual vs predicted values
def plot_predictions(y_true, y_pred, model_name, data_version, n=300):

    # create folder for saving plots if it doesn't exist
    os.makedirs(f"plots/{data_version}", exist_ok=True)

    plt.figure(figsize=(12, 5))

    # plot only first n values
    plt.plot(y_true[:n], label="True Values")
    plt.plot(y_pred[:n], label="Predictions")

    plt.title(f"{model_name} — True vs Predicted (first {n})")
    plt.xlabel("Time Step")
    plt.ylabel("Value")
    plt.legend()
    plt.tight_layout()

    # save plot to file
    save_path = f"plots/{data_version}/{model_name}_predictions.png"
    plt.savefig(save_path, dpi=150)
    plt.close()

    print(f"Prediction plot saved: {save_path}")


# evaluate model performance on test data
def evaluate(model, X_test, y_test, data_version, csv_path="evaluation_results.csv"):

    # load scaler used during training
    scaler = joblib.load(f"scalers/{data_version}_scaler.joblib")

    # make predictions
    y_pred = model.predict(X_test, verbose=0)

    # convert predictions back to original scale
    y_pred = scaler.inverse_transform(y_pred).flatten()

    # convert true values back to original scale
    y_true = scaler.inverse_transform(y_test.reshape(-1, 1)).flatten()

    # plot predictions vs actual values
    plot_predictions(y_true, y_pred, model.name, data_version)

    # compute evaluation metrics
    mae = mean_absolute_error(y_true, y_pred)  # average error
    mse = mean_squared_error(y_true, y_pred)  # squared error
    rmse = np.sqrt(mse)  # root mean squared error

    # percentage error
    mape = np.mean(np.abs((y_true - y_pred) / np.maximum(y_true, 1e-3))) * 100

    r2 = r2_score(y_true, y_pred)  # goodness of fit
    evs = explained_variance_score(y_true, y_pred)  # variance explained

    # store results
    results = {
        "Model": model.name,
        "Data": data_version,
        "MAE": round(mae, 2),
        "MSE": round(mse, 2),
        "RMSE": round(rmse, 2),
        "MAPE": round(mape, 2),
        "R2": round(r2, 4),
        "EVS": round(evs, 4),
    }

    # print results
    print(f"\n{model.name} — {data_version}")
    print(f"MAE:  {results['MAE']}")
    print(f"MSE:  {results['MSE']}")
    print(f"RMSE: {results['RMSE']}")
    print(f"MAPE: {results['MAPE']}")
    print(f"R2:   {results['R2']}")
    print(f"EVS:  {results['EVS']}")

    # save results into CSV file
    df = pd.DataFrame([results])
    df.to_csv(csv_path, mode="a", header=not os.path.exists(csv_path), index=False)

    return results
