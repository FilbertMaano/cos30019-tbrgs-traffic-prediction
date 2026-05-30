# DCRNN Test Set Evaluation — Design Spec

**Date:** 2026-05-30
**Scope:** Add test set metrics (MAE, RMSE, MAPE) and predicted vs actual plot to `dcrnn_eval.ipynb`
**Out of scope:** Comparison table with LSTM/GRU (separate task, depends on this output)

---

## Context

`dcrnn_eval.ipynb` currently computes **val MAE** per checkpoint to identify the best model (epo38, val_MAE=52.66). It does not yet evaluate on the **test set** or compute RMSE/MAPE.

LSTM/GRU already has full metrics in `lstm_gru/evaluation_results.csv`. This task produces an equivalent `dcrnn_evaluation_results.csv` so the two can later be merged for comparison.

---

## Design

### Location
New cells appended to `dcrnn_eval.ipynb` after existing cell 5 (checkpoint MAE plot). Existing cells are not modified.

### Cell 6 — Metric functions

Three helper functions, each takes `y_true` and `y_pred` as flat numpy arrays (already inverse-transformed to vehicles/15 min):

```python
def compute_mae(y_true, y_pred) -> float
def compute_rmse(y_true, y_pred) -> float
def compute_mape(y_true, y_pred) -> float
```

- `compute_mae`: `np.mean(np.abs(y_true - y_pred))`
- `compute_rmse`: `np.sqrt(np.mean((y_true - y_pred) ** 2))`
- `compute_mape`: `np.mean(np.abs((y_true - y_pred) / np.maximum(y_true, 1e-3))) * 100`
  - Uses `np.maximum(y_true, 1e-3)` floor — consistent with `lstm_gru/evals.py`
  - Note: MAPE will be inflated by near-zero traffic slots (3am). To be addressed separately.

### Cell 7 — `evaluate_test_set(ckpt_path)`

Wrapper function that:
1. Loads checkpoint using same warm-up pattern as existing `evaluate_checkpoint()`
2. Runs inference on full test set (uses `data['test_loader']`)
3. Collects all predictions and ground truth, stacks into arrays
4. Inverse-transforms both via `scaler.inverse_transform()`
5. Extracts **step 1 predictions only** (next 15 min) across all 40 nodes — consistent with LSTM/GRU for fair comparison
6. Calls `compute_mae`, `compute_rmse`, `compute_mape`
7. Computes R2 score via `sklearn.metrics.r2_score`
8. Prints results to notebook output
9. Saves to `dcrnn_evaluation_results.csv` with columns: `Model, Data, MAE, RMSE, MAPE, R2`
   - `Model` = `"DCRNN"`, `Data` = `"scats_oct2006"`

### Cell 8 — `plot_predictions(y_true, y_pred, site_idx=0, n=300)`

Plot function that:
- Takes `y_true` and `y_pred` shaped `(num_samples, 12, 40)` (before flattening)
- Extracts **step 1** predictions for `site_idx` → continuous time series of length `num_samples`
- Plots first `n=300` time steps: predicted (orange) vs actual (blue)
- Title: `"DCRNN — Predicted vs Actual (Site index {site_idx}, Step 1)"`
- Saves to `dcrnn_predictions.png`

### Cell 9 — Execution

```python
results, y_true_all, y_pred_all = evaluate_test_set('DCRNN_PyTorch/models/epo38.tar')
plot_predictions(y_true_all, y_pred_all, site_idx=0, n=300)
```

---

## Output files

| File | Contents |
|------|----------|
| `dcrnn_evaluation_results.csv` | Model, Data, MAE, RMSE, MAPE, R2 — 1 row for DCRNN |
| `dcrnn_predictions.png` | Predicted vs actual plot, site 0, first 300 steps |

---

## What this does NOT cover

- Comparison table merging DCRNN + LSTM/GRU results (next task)
- MAPE correction for near-zero traffic (deferred)
- Per-step metric breakdown (not needed per user decision)
- Connecting DCRNN output to `tbrgs.py` flow_dict (separate task)
