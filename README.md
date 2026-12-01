# OCD-method

Mã, dữ liệu và kết quả của bài "Overlapping Community Detection via Optimal Transport and Statistical Inference"
(DOT-CCM). Bản đúng như lúc nộp bài nằm ở tag `v3-frozen`; nhánh `main` là cùng phương pháp và cùng kết quả, mã được
sắp xếp lại.

## Thư mục

| Thư mục | Nội dung |
|---|---|
| `dotccm/` | DOT-CCM: hồ sơ PPR (`diffusion.py`), vận tải tối ưu (`transport.py`), cây gộp (`hierarchy.py`), chọn lõi (`selection.py`), CCM và p-value compound Poisson (`ccm.py`, `cpoisson.py`); `config.json` là cấu hình của bài, `config_v2.json` là bản trước |
| `methods/` | một tệp cho mỗi phương pháp; `wghac/` là mã wGHAC của Prokop, Dráždilová và Platoš (PLoS ONE, 2024) kèm bộ gọi các phương pháp so sánh |
| `bench/` | nạp dữ liệu, độ đo, kiểm định, chạy song song |
| `experiments/` | các thí nghiệm của bài và `report.py` sinh mọi bảng |
| `data/` | BM1 (`kiem_tra_1`), BM2 (`kiem_tra_2`), BM3 protein (`kiem_tra_3`), N = 5000 (`kiem_tra_2_thoi_gian`); niêm phong bằng `DANH_SACH_TEP.csv` |
| `data_extra/` | tập chọn (`tune_*`), tập khóa (`locked_*`), ba mạng ứng dụng |
| `results/` | kết quả; `REPORT.md` là mọi bảng và con số của bài |
| `tools/` | OSLOM, BigCLAM, ClusterONE, khoảng cách vết kín của wGHAC; nguồn ở `tools/SOURCES.tsv` |

Trong mã: `test1` = BM1, `test2` = BM2, `test3` = BM3; `proposed` = DOT-CCM.

## Môi trường

Ubuntu 22.04 (WSL2), Python 3.10.12, Java 17 cho ClusterONE (`tools/java/` hoặc `java` của hệ thống), `libgomp1`.

```
pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
```

## Chạy

Chạy từ thư mục gốc. Lệnh nào cũng bỏ qua mạng đã có kết quả, thêm `--rerun` để chạy lại.

```
python3 run.py <phương pháp> <bộ>                 # một phương pháp trên một bộ (ghi vào results/raw/)
python3 -m experiments.trees                      # cây Pha I của mọi mạng (bộ đệm)
python3 -m experiments.phase2                     # lưới Pha II trên cây; ghi luôn phủ DOT-CCM vào results/raw/
python3 -m experiments.rescore                    # chấm mọi lượt (ghi results/scores.csv)
python3 -m experiments.null                       # Bảng 2
python3 -m experiments.timing                     # Bảng 4 (máy phải rảnh)
python3 -m experiments.ablation                   # Bảng 5, 6
python3 -m experiments.sensitivity                # độ nhạy q, tau, m, hệ số gốc
python3 -m experiments.applications run           # ba mạng ứng dụng
python3 -m experiments.heights                    # đảo độ cao gộp
python3 -m experiments.report                     # results/REPORT.md
```

Cấu hình Pha II được chọn trên tập chọn theo `results/PROTOCOL.md`, sau đó tập khóa chỉ chạy một lần.

## Kiểm tra

```
python3 -m pytest -q tests
python3 tests/smoke.py
```
