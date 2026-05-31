# TBRGS – DCRNN Traffic Predictor

## Bối cảnh

Assignment 2B – COS30019. Team 2 người:
- **Bạn tôi (yash)**: LSTM + GRU + GUI (`gui.py`, `models.py`, `tbrgs.py`, `travel_time.py`, `data_pipeline.py`, `graph_builder.py`)
- **Tôi**: DCRNN — bắt cả spatial (graph diffusion) lẫn temporal (GRU), phù hợp hơn Transformer cho multi-node prediction

Repo DCRNN: https://github.com/chnsh/DCRNN_PyTorch

---

## Dữ liệu đầu vào

40 SCATS intersections, tháng 10/2006, slot 15 phút. Dùng `clean` DataFrame từ `eda.ipynb` (sau Step 4.2):
- Cột: `datetime`, `vehicle_count`, `SCATS Number` — 116,188 dòng
- **Không dùng** `X_train_scaled`/`y_train_scaled` — pipeline làm lại theo format DCRNN

**Tóm tắt eda.ipynb:** Load Excel (4192×106) → fix Date → melt wide→long (402,432 dòng) → groupby sum per site (116,160) → fill gaps interpolate → `clean` (116,188). Steps 6–8 (sliding window LSTM) **không dùng cho DCRNN**. Lat/lon lấy từ `df` gốc còn trong memory notebook.

---

## Kiến trúc DCRNN

```
Input (batch, 12, num_nodes=40, input_dim=2)
  → Diffusion Convolution trên graph    # spatial relationship
  → GRU (seq2seq encoder-decoder)       # temporal relationship
Output (batch, 12, num_nodes=40, 1)     # 12 bước tới cho tất cả sites
```

DCRNN dự đoán **12 bước tới** (3 giờ), không phải 1 bước như LSTM/GRU.

---

## Cấu trúc file

```
DCRNN_PyTorch/              # clone từ github.com/chnsh/DCRNN_PyTorch
data/
  scats_traffic.h5          # SCATS data dạng HDF5 (datetime × 40 sites)
  sensor_graph/
    site_coords.csv         # 40 sites + lat/lon (đã có; site 4266 xem Ghi chú)
    sensor_ids.txt          # danh sách SCATS Number
    distances_scats.csv     # pairwise Haversine (km)
    adj_mx.pkl              # adjacency matrix
  SCATS/                    # train.npz, val.npz, test.npz
  model/dcrnn_scats.yaml    # config training
dcrnn_train.ipynb           # notebook end-to-end
```

**Chạy GUI của teammate:** `python gui.py` (cần `pip install PyQt5`)

---

## Tiến trình

| # | Bước | Trạng thái | Ghi chú |
|---|------|-----------|---------|
| 1 | Clone DCRNN_PyTorch | ✅ Done | `DCRNN_PyTorch/` đã có |
| — | Export `site_coords.csv` | ✅ Done | 40 sites + lat/lon; site 4266 đã fix tọa độ |
| 2 | Export `scats_traffic.h5` | ✅ Done | EDA cell `58e93f66`; shape (2976, 40) |
| 3a | Tạo `sensor_ids.txt` | ✅ Done | EDA cell `5461a484`; comma-separated, một dòng |
| 3b | Tạo `distances_scats.csv` | ✅ Done | EDA cell `6242fa2a`; pairwise Haversine, cột from/to/distance |
| 4 | Build `adj_mx.pkl` | ✅ Done | shape (40,40), 592 non-zero entries |
| 5 | Generate train/val/test.npz | ✅ Done | 2067/295/591 samples (70/10/20), shape (N,12,40,2) |
| 6 | Tạo `dcrnn_scats.yaml` | ✅ Done | `DCRNN_PyTorch/data/model/dcrnn_scats.yaml`; num_nodes=40, dataset_dir=../data/SCATS |
| 7 | Train model | ✅ Done | Early stop epoch 88; best checkpoint `models/epo38.tar`; train_mae≈23, val_mae≈52.66, test_mae≈55.71 (xe/15 phút) |
| 8 | Evaluate | ✅ Done | Test set (step-1, 40 nodes): MAE=26.48, RMSE=40.62, MAPE=23206% (inflated), R2=0.9766 — `dcrnn_evaluation_results.csv` |
| 9 | Plot predicted vs actual | ✅ Done | `dcrnn_predictions_site970.png` — SCATS site 970, 300 bước đầu |
| 10 | So sánh với teammate | ✅ Done | `dcrnn_eval.ipynb` cells 11–13: MSE+EVS tính từ predictions, merge data1, bar chart 6 metrics → `model_comparison.csv` + `model_comparison_chart.png` |
| 11 | Cập nhật report | ✅ Done | Xem `report_dcrnn_edits.md` — draft sẵn cho: contribution, DCRNN description, eval table, insights, conclusion |

---

## Metrics đánh giá

> ⚠️ Teammate dùng classification (Low/Med/High) + accuracy + 5-fold shuffle CV → inflate kết quả (model thấy "tương lai"). DCRNN dùng regression + time-based split (80/10/10) — đúng cho time-series. Chưa thống nhất cách so sánh.

Tính trên **giá trị thực (inverse_transform)**: MAE (xe/15 phút), RMSE, MAPE (%), Training time (s), Số parameters.

Split mặc định theo library: **70% train / 10% val / 20% test** (time-based, không shuffle).

---

## Ghi chú quan trọng

- **Site 4266**: `site_coords.csv` có tọa độ sai `(0.0, 0.0)` — khi build `distances_scats.csv` dùng tọa độ đúng `(-37.825297, 145.043447)` lấy từ `gui.py`
- Model weights không commit vào git (`*.pt`, `*.pkl` trong `.gitignore`)
- `eda.ipynb` giữ nguyên Steps 1–5, bỏ Steps 6–8 (sliding window pipeline cũ)
- **So sánh step-1** (fair comparison): DCRNN MAE=26.48 / RMSE=40.62 / R2=0.9766 thắng LSTM (29.46/45.81/0.9709) và GRU (29.50/45.70/0.9710)
- **MAPE bị inflate** (~23000%) do traffic gần 0 lúc 3h sáng — dùng MAE/RMSE/R2 để compare, note MAPE trong report
- DCRNN multi-step (12 bước) vs teammate single-step — đã giải quyết bằng cách lấy step-1 của DCRNN để so sánh công bằng

---

## Format file theo yêu cầu library (không sửa DCRNN_PyTorch)

> ⚠️ Không chỉnh sửa code trong `DCRNN_PyTorch/`. Mọi điều chỉnh format phải thực hiện ở EDA hoặc script riêng.

| File | Script library đọc | Format bắt buộc |
|------|-------------------|-----------------|
| `sensor_ids.txt` | `gen_adj_mx.py` — `f.read().strip().split(',')` | Comma-separated, **một dòng duy nhất**, không header. Tạo từ EDA cell `5461a484` bằng `",".join(...)` |
| `distances_scats.csv` | `gen_adj_mx.py` — `pd.read_csv(..., dtype={'from': 'str', 'to': 'str'})` | Ba cột: `from`, `to`, `distance`; cột `from`/`to` phải là **string** (không phải int) |
| `scats_traffic.h5` | `generate_training_data.py` — `pd.read_hdf(...)` | Pandas DataFrame; index = `datetime`, columns = SCATS Number (sorted tăng dần); key=`'df'`. Tạo từ EDA cell `58e93f66` |
| `adj_mx.pkl` | `dcrnn_supervisor.py` | Pickle chứa `[sensor_ids, sensor_id_to_ind, adj_mx]`; tạo bởi `gen_adj_mx.py` — không tạo tay |
| `train/val/test.npz` | `dcrnn_supervisor.py` | Keys: `x`, `y`, `x_offsets`, `y_offsets`; shape `(N, 12, 40, 2)` — tạo bởi `generate_training_data.py` |
