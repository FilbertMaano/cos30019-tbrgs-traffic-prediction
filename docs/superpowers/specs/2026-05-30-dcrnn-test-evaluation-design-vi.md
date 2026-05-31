# Kế hoạch: Đánh giá DCRNN trên tập Test

**Ngày:** 2026-05-30
**Làm gì:** Thêm các ô (cell) mới vào `dcrnn_eval.ipynb` để tính MAE, RMSE, MAPE và vẽ biểu đồ dự đoán
**Không làm:** Bảng so sánh với LSTM/GRU (làm sau khi bước này xong)

---

## Bối cảnh

File `dcrnn_eval.ipynb` hiện tại chỉ đang tính **val MAE** (sai số trên tập validation) cho từng checkpoint để tìm model tốt nhất (epo38, val_MAE = 52.66).

Chưa có:
- Đánh giá trên **tập test** (dữ liệu model chưa từng thấy)
- Các metric RMSE và MAPE
- Biểu đồ predicted vs actual

Teammate đã có đủ các metric này cho LSTM/GRU trong `lstm_gru/evaluation_results.csv`. Bước này tạo ra file `dcrnn_evaluation_results.csv` tương đương để sau dễ ghép lại so sánh.

---

## Sẽ thêm những gì vào notebook?

### Cell 6 — 3 hàm tính metric

Ba hàm nhỏ, mỗi hàm nhận vào 2 mảng số (`y_true` = thực tế, `y_pred` = dự đoán, đều đã đổi về đơn vị xe/15 phút) và trả về 1 con số:

```
compute_mae(y_true, y_pred)   → trung bình sai bao nhiêu xe
compute_rmse(y_true, y_pred)  → như MAE nhưng phạt nặng lỗi lớn
compute_mape(y_true, y_pred)  → sai bao nhiêu phần trăm
```

Lưu ý MAPE: dùng tạm cách giống teammate (`np.maximum(y_true, 1e-3)`) để tránh chia cho 0 lúc traffic = 0. Con số MAPE có thể bị cao bất thường — sẽ giải thích và xử lý sau.

---

### Cell 7 — Hàm `evaluate_test_set(ckpt_path)`

Hàm chính, làm các việc sau theo thứ tự:

1. **Load checkpoint epo38** — dùng lại cách warm-up giống `evaluate_checkpoint()` đã có
2. **Chạy model trên toàn bộ tập test** — thu thập tất cả dự đoán và giá trị thực
3. **Đổi về xe thực** — dùng `scaler.inverse_transform()` (bỏ chuẩn hóa)
4. **Chỉ lấy step 1** (dự đoán 15 phút tới) trên tất cả 40 nodes — nhất quán với LSTM/GRU để so sánh công bằng
5. **Gọi 3 hàm metric** — tính MAE, RMSE, MAPE
6. **Tính thêm R2** — độ khớp tổng thể (dùng sklearn)
7. **In kết quả** ra notebook
8. **Lưu vào file CSV** tên `dcrnn_evaluation_results.csv`, các cột: `Model, Data, MAE, RMSE, MAPE, R2`

---

### Cell 8 — Hàm `plot_predictions(y_true, y_pred, site_idx=0, n=300)`

Vẽ biểu đồ dự đoán vs thực tế:

- Chọn **1 giao lộ** (mặc định site đầu tiên, index 0)
- Lấy dự đoán **bước 1** (15 phút tới) từ mỗi cửa sổ dự đoán → ghép thành chuỗi thời gian liên tục
- Vẽ **300 time step đầu tiên** (tương đương ~75 giờ dữ liệu)
- Lưu thành file `dcrnn_predictions.png`

> Tại sao lấy bước 1? Vì DCRNN predict 12 bước cùng lúc, nhưng để so sánh dễ với LSTM/GRU (chỉ predict 1 bước) thì lấy bước gần nhất là hợp lý nhất.

---

### Cell 9 — Chạy

```python
results, y_true_all, y_pred_all = evaluate_test_set('DCRNN_PyTorch/models/epo38.tar')
plot_predictions(y_true_all, y_pred_all, site_idx=0, n=300)
```

---

## Kết quả tạo ra

| File | Nội dung |
|------|----------|
| `dcrnn_evaluation_results.csv` | 1 hàng: DCRNN — MAE, RMSE, MAPE, R2 trên tập test |
| `dcrnn_predictions.png` | Biểu đồ predicted vs actual, giao lộ 0, 300 bước đầu |

---

## Chưa làm trong bước này

- Bảng so sánh DCRNN vs LSTM vs GRU (bước tiếp theo)
- Sửa MAPE bị inflate lúc traffic = 0 (để sau)
- Metric riêng từng bước (step 1 → step 12) — không cần theo quyết định đã chọn
- Nối DCRNN với `tbrgs.py` để dùng dự đoán cho tìm đường (bước riêng)
