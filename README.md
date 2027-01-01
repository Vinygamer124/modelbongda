# Premier League 2026/27: mô hình xác suất

Elo từng đội, xác suất thắng/hoà/thua, dự đoán tỉ số, mô phỏng vô địch / top 4 / xuống hạng, xuất PNG.

## Chạy
```bash
pip install -r requirements.txt
python main.py                          # tải dữ liệu mới nhất và tính lại
python main.py --match Arsenal Liverpool
python tests/test_offline.py            # kiểm tra không cần mạng
```

## Đưa lên GitHub
```bash
git init -b main && git add . && git commit -m "init"
gh repo create epl-model --public --source=. --push
```
Vào tab **Actions → update → Run workflow** để cập nhật bất cứ lúc nào. Workflow cũng tự chạy thứ Ba và thứ Sáu.
Nếu bước push bị từ chối: Settings → Actions → General → Workflow permissions → Read and write.

## Kết quả (`output/`)
| File | Nội dung |
|---|---|
| `elo.png`, `champion.png`, `forecast.png` | Elo, đội vô địch, dự báo cuối mùa |
| `standings.png`, `next_matches.png` | Bảng xếp hạng, 10 trận sắp tới |
| `predictions.csv` | Mọi trận chưa đá |
| `results_vs_model.csv`, `metrics.json` | So dự đoán trước trận với kết quả thật |

## Mô hình
- Elo: K=20, lợi thế sân nhà 60, nhân hệ số theo cách biệt bàn thắng, khởi động từ 2021/22 (Premier League + Championship).
- Bàn thắng: hồi quy Poisson theo chênh lệch Elo, hiệu chỉnh Dixon-Coles cho tỉ số thấp.
- Mùa giải: 20.000 lần Monte Carlo, có nhiễu Elo để phản ánh sự bất định.
- Chưa tính chấn thương, chuyển nhượng, HLV. Điểm bị trừ khai báo ở `epl/config.py`.

Nguồn: football-data.co.uk và API Fantasy Premier League (dự phòng: football-data).
