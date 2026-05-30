# DCRNN Test Set Evaluation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add 4 new cells to `dcrnn_eval.ipynb` that compute MAE/RMSE/MAPE/R2 on the test set (step-1 predictions) and plot predicted vs actual for one site.

**Architecture:** Append cells after the existing checkpoint-sweep plot (Cell 5). Three helper functions (compute_mae, compute_rmse, compute_mape) feed into a wrapper `evaluate_test_set()` that collects step-1 predictions across all test batches, computes metrics, and writes `dcrnn_evaluation_results.csv`. A separate `plot_predictions()` function draws the predicted vs actual chart.

**Tech Stack:** PyTorch (CPU), NumPy, Matplotlib, scikit-learn (r2_score), pandas (CSV write), existing DCRNN_PyTorch library already in sys.path.

---

## File Map

| File | Action |
|------|--------|
| `dcrnn_eval.ipynb` | Append Cells 6–9 (do NOT modify Cells 0–5) |
| `dcrnn_evaluation_results.csv` | Created by Cell 9 execution |
| `dcrnn_predictions.png` | Created by Cell 9 execution |

---

## Task 1: Add metric functions (Cell 6)

**Files:**
- Modify: `dcrnn_eval.ipynb` — append new cell after last existing cell

- [ ] **Step 1: Append Cell 6 using NotebookEdit**

Add the following cell to `dcrnn_eval.ipynb`:

```python
import pandas as pd
from sklearn.metrics import r2_score


def compute_mae(y_true, y_pred):
    return float(np.mean(np.abs(y_true - y_pred)))


def compute_rmse(y_true, y_pred):
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def compute_mape(y_true, y_pred):
    # np.maximum floor prevents division by zero for near-zero traffic slots
    return float(np.mean(np.abs((y_true - y_pred) / np.maximum(y_true, 1e-3))) * 100)


print('Metric functions defined')
```

- [ ] **Step 2: Run Cell 6 and verify output**

Expected output:
```
Metric functions defined
```

No import errors. If `sklearn` is missing: `pip install scikit-learn`.

---

## Task 2: Add `evaluate_test_set()` (Cell 7)

**Files:**
- Modify: `dcrnn_eval.ipynb` — append Cell 7

- [ ] **Step 1: Append Cell 7 using NotebookEdit**

```python
def evaluate_test_set(ckpt_path):
    """Load best checkpoint, run on test set (step 1 only), compute and save metrics."""
    model = DCRNNModel(adj_mx, logger, **MODEL_KWARGS)
    model.eval()

    # Warm-up: initialise lazy parameters before load_state_dict
    with torch.no_grad():
        for x_np, _ in data['test_loader'].get_iterator():
            model(_prep_x(x_np))
            break

    ckpt = torch.load(ckpt_path, map_location='cpu')
    model.load_state_dict(ckpt['model_state_dict'], strict=False)
    model.eval()

    all_preds = []
    all_truth = []

    with torch.no_grad():
        for x_np, y_np in data['test_loader'].get_iterator():
            x = _prep_x(x_np)
            y = torch.from_numpy(y_np).float().permute(1, 0, 2, 3)
            y = y[..., :OUTPUT_DIM].view(HORIZON, -1, NUM_NODES * OUTPUT_DIM)

            out = model(x)  # shape: (12, batch, 40)

            # Step 1 only (index 0) — comparable to LSTM/GRU single-step prediction
            pred_step1 = scaler.inverse_transform(out[0]).numpy()   # (batch, 40)
            true_step1 = scaler.inverse_transform(y[0]).numpy()     # (batch, 40)

            all_preds.append(pred_step1)
            all_truth.append(true_step1)

    y_pred_all = np.concatenate(all_preds, axis=0)   # (N_test, 40)
    y_true_all = np.concatenate(all_truth, axis=0)   # (N_test, 40)

    # Flatten across all nodes for scalar metrics
    y_pred_flat = y_pred_all.flatten()
    y_true_flat = y_true_all.flatten()

    mae  = compute_mae(y_true_flat, y_pred_flat)
    rmse = compute_rmse(y_true_flat, y_pred_flat)
    mape = compute_mape(y_true_flat, y_pred_flat)
    r2   = r2_score(y_true_flat, y_pred_flat)

    print('DCRNN — Test Set (Step 1, all 40 nodes)')
    print(f'  MAE:  {mae:.4f} xe/15 phút')
    print(f'  RMSE: {rmse:.4f} xe/15 phút')
    print(f'  MAPE: {mape:.4f} %')
    print(f'  R2:   {r2:.4f}')

    results = {
        'Model': 'DCRNN',
        'Data':  'scats_oct2006',
        'MAE':   round(mae,  2),
        'RMSE':  round(rmse, 2),
        'MAPE':  round(mape, 2),
        'R2':    round(r2,   4),
    }

    pd.DataFrame([results]).to_csv('dcrnn_evaluation_results.csv', index=False)
    print('Saved: dcrnn_evaluation_results.csv')

    return results, y_true_all, y_pred_all


print('evaluate_test_set() defined')
```

- [ ] **Step 2: Run Cell 7 and verify output**

Expected:
```
evaluate_test_set() defined
```

No errors. Function is not called yet — just defined.

---

## Task 3: Add `plot_predictions()` (Cell 8)

**Files:**
- Modify: `dcrnn_eval.ipynb` — append Cell 8

- [ ] **Step 1: Append Cell 8 using NotebookEdit**

```python
def plot_predictions(y_true, y_pred, site_idx=0, n=300):
    """Plot step-1 predicted vs actual for one site, first n timesteps.

    Args:
        y_true:   numpy array (N_test, 40) — actual values
        y_pred:   numpy array (N_test, 40) — predicted values
        site_idx: which of the 40 nodes to plot (default 0)
        n:        number of timesteps to show (default 300)
    """
    y_true_site = y_true[:n, site_idx]
    y_pred_site = y_pred[:n, site_idx]

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(y_true_site, label='Actual',    color='steelblue')
    ax.plot(y_pred_site, label='Predicted', color='orange', linestyle='--')

    ax.set_xlabel('Time Step (15 min intervals)', fontsize=12)
    ax.set_ylabel('Vehicle Count',               fontsize=12)
    ax.set_title(
        f'DCRNN — Predicted vs Actual (Site index {site_idx}, Step 1)',
        fontsize=14
    )
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig('dcrnn_predictions.png', dpi=150)
    plt.show()
    print('Saved: dcrnn_predictions.png')


print('plot_predictions() defined')
```

- [ ] **Step 2: Run Cell 8 and verify output**

Expected:
```
plot_predictions() defined
```

---

## Task 4: Execution cell + verify all outputs (Cell 9)

**Files:**
- Modify: `dcrnn_eval.ipynb` — append Cell 9

- [ ] **Step 1: Append Cell 9 using NotebookEdit**

```python
results, y_true_all, y_pred_all = evaluate_test_set('DCRNN_PyTorch/models/epo38.tar')
plot_predictions(y_true_all, y_pred_all, site_idx=0, n=300)
```

- [ ] **Step 2: Run Cell 9 and verify printed metrics**

Expected output (values will vary, but must be in this shape):
```
DCRNN — Test Set (Step 1, all 40 nodes)
  MAE:  XX.XXXX xe/15 phút
  RMSE: XX.XXXX xe/15 phút
  MAPE: XXXX.XX %
  R2:   0.XXXX
Saved: dcrnn_evaluation_results.csv
Saved: dcrnn_predictions.png
```

Sanity checks:
- MAE should be in range 30–80 (comparable to val_MAE=52.66)
- RMSE > MAE always
- R2 between 0 and 1
- Plot shows two lines that roughly follow each other

- [ ] **Step 3: Verify `dcrnn_evaluation_results.csv` was created**

Open the file and confirm it contains exactly 1 data row with columns: `Model, Data, MAE, RMSE, MAPE, R2`.

- [ ] **Step 4: Verify `dcrnn_predictions.png` was created**

Open the image and confirm two lines (actual + predicted) are visible over ~300 time steps.

- [ ] **Step 5: Commit**

```bash
git add dcrnn_eval.ipynb dcrnn_evaluation_results.csv dcrnn_predictions.png
git commit -m "Add DCRNN test set evaluation: MAE, RMSE, MAPE, R2, predicted vs actual plot"
```
