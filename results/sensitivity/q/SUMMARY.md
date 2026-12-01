# Độ nhạy theo q của Pha II (sau khi đã khóa cấu hình)

Cập nhật 2026-11-16 14:10. Pha I v3 từ cây đã lưu; p-value compound Poisson, ξ ~ Gamma. Dòng q = 0,1 tính bằng `revision/q_sensitivity.py`; các dòng khác lấy từ `results/revision/phase2`. Đây là phân tích độ nhạy, không dùng để chọn lại cấu hình (cấu hình đã chọn: CP, họ node, q = 0,05).

Đối chiếu: cp_node_0.05 tính lại trùng `results/revision/phase2` (phủ và số mức thuộc thêm) trên 272 / 272 mạng.

## Tập chọn (tune1 + tune2) (52 mạng)

| Cấu hình | ONMI | ONF1 | Omega | Mức thuộc thêm (TB) | Sai (TB) | Tỉ lệ đúng | Sai trên mạng không chồng lấn (TB) | Đỉnh có thêm (TB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 | 0.794 | 0.779 | 0.801 | 281.1 | 53.0 | 0.811 | 10.5 | - |
| Pha I v3, bỏ Pha II | 0.692 | 0.365 | 0.719 | 0.0 | 0.0 | - | 0.0 | - |
| CP, họ node, q = 0.001 | 0.713 | 0.466 | 0.734 | 32.4 | 0.1 | 0.998 | 0.0 | 20.1 |
| CP, họ node, q = 0.01 | 0.735 | 0.565 | 0.755 | 72.5 | 0.4 | 0.994 | 0.0 | 38.4 |
| CP, họ node, q = 0.05 | 0.764 | 0.676 | 0.783 | 129.8 | 3.1 | 0.976 | 0.9 | 64.3 |
| CP, họ node, q = 0.1 (mới) | 0.782 | 0.733 | 0.801 | 168.5 | 6.8 | 0.959 | 2.0 | 81.6 |
| CP, họ global, q = 0.001 | 0.699 | 0.400 | 0.723 | 10.6 | 0.0 | 0.998 | 0.0 | 8.6 |
| CP, họ global, q = 0.01 | 0.711 | 0.450 | 0.733 | 32.0 | 0.1 | 0.996 | 0.0 | 20.2 |
| CP, họ global, q = 0.05 | 0.728 | 0.513 | 0.748 | 63.2 | 0.5 | 0.991 | 0.0 | 35.1 |
| CP, họ global, q = 0.1 (mới) | 0.739 | 0.555 | 0.760 | 86.9 | 1.4 | 0.984 | 0.0 | 46.1 |

q = 0,1 so với q = 0,05 (họ node), theo mạng (52 cặp): chênh ONMI trung bình +0.0182, thắng / thua 36 / 8, Wilcoxon hai phía p = 1.1e-06.

Nếu lưới chọn có thêm q = 0,1, luật chọn trong `results/round_c/PROTOCOL.md` (ONMI trung bình, hòa trong 0.005 thì ít mức thuộc sai hơn trên mạng không chồng lấn, rồi q nhỏ hơn) sẽ chọn `cp_node_0.1`.

## Tập khóa (lock1 + lock2) (52 mạng)

| Cấu hình | ONMI | ONF1 | Omega | Mức thuộc thêm (TB) | Sai (TB) | Tỉ lệ đúng | Sai trên mạng không chồng lấn (TB) | Đỉnh có thêm (TB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 | 0.808 | 0.815 | 0.828 | 318.5 | 67.0 | 0.790 | 9.1 | - |
| Pha I v3, bỏ Pha II | 0.691 | 0.368 | 0.722 | 0.0 | 0.0 | - | 0.0 | - |
| CP, họ node, q = 0.05 | 0.765 | 0.688 | 0.787 | 130.2 | 2.8 | 0.978 | 0.9 | 65.3 |
| CP, họ node, q = 0.1 (mới) | 0.784 | 0.750 | 0.807 | 173.4 | 7.6 | 0.956 | 2.0 | 83.7 |
| CP, họ global, q = 0.1 (mới) | 0.737 | 0.561 | 0.762 | 81.3 | 1.4 | 0.983 | 0.0 | 43.7 |

q = 0,1 so với q = 0,05 (họ node), theo mạng (52 cặp): chênh ONMI trung bình +0.0185, thắng / thua 33 / 10, Wilcoxon hai phía p = 1.2e-06.

## Kiểm tra 1 (108 mạng)

| Cấu hình | ONMI | ONF1 | Omega | Mức thuộc thêm (TB) | Sai (TB) | Tỉ lệ đúng | Sai trên mạng không chồng lấn (TB) | Đỉnh có thêm (TB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 | 0.768 | 0.831 | 0.788 | 455.5 | 78.6 | 0.827 | 8.0 | - |
| Pha I v3, bỏ Pha II | 0.583 | 0.295 | 0.611 | 0.0 | 0.0 | - | 0.0 | - |
| CP, họ node, q = 0.001 | 0.622 | 0.443 | 0.642 | 59.7 | 0.1 | 0.999 | 0.0 | 39.4 |
| CP, họ node, q = 0.01 | 0.658 | 0.562 | 0.679 | 126.8 | 0.5 | 0.996 | 0.1 | 73.4 |
| CP, họ node, q = 0.05 | 0.703 | 0.684 | 0.725 | 212.8 | 2.7 | 0.987 | 0.8 | 113.8 |
| CP, họ node, q = 0.1 (mới) | 0.730 | 0.749 | 0.753 | 269.9 | 6.4 | 0.976 | 1.8 | 139.4 |
| CP, họ global, q = 0.001 | 0.599 | 0.351 | 0.623 | 23.5 | 0.0 | 1.000 | 0.0 | 18.1 |
| CP, họ global, q = 0.01 | 0.622 | 0.436 | 0.644 | 62.3 | 0.1 | 0.999 | 0.0 | 42.3 |
| CP, họ global, q = 0.05 | 0.654 | 0.533 | 0.675 | 120.1 | 0.7 | 0.994 | 0.0 | 73.3 |
| CP, họ global, q = 0.1 (mới) | 0.674 | 0.592 | 0.696 | 160.4 | 1.6 | 0.990 | 0.0 | 93.8 |

q = 0,1 so với q = 0,05 (họ node), theo tô-pô, trung bình ba chế độ trọng số (36 cặp): chênh ONMI trung bình +0.0276, thắng / thua 29 / 5, Wilcoxon hai phía p = 2.1e-06.

## Kiểm tra 2 (50 mạng)

| Cấu hình | ONMI | ONF1 | Omega | Mức thuộc thêm (TB) | Sai (TB) | Tỉ lệ đúng | Sai trên mạng không chồng lấn (TB) | Đỉnh có thêm (TB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 | 0.867 | 0.806 | 0.884 | 191.5 | 53.0 | 0.723 | 13.1 | - |
| Pha I v3, bỏ Pha II | 0.792 | 0.465 | 0.816 | 0.0 | 0.0 | - | 0.0 | - |
| CP, họ node, q = 0.001 | 0.810 | 0.564 | 0.830 | 23.1 | 0.1 | 0.995 | 0.0 | 17.6 |
| CP, họ node, q = 0.01 | 0.827 | 0.652 | 0.844 | 45.6 | 0.4 | 0.992 | 0.0 | 32.6 |
| CP, họ node, q = 0.05 | 0.850 | 0.747 | 0.865 | 81.0 | 3.4 | 0.958 | 0.9 | 54.9 |
| CP, họ node, q = 0.1 (mới) | 0.862 | 0.794 | 0.877 | 106.4 | 8.0 | 0.925 | 3.0 | 70.1 |
| CP, họ global, q = 0.001 | 0.799 | 0.495 | 0.821 | 9.2 | 0.0 | 0.998 | 0.0 | 7.4 |
| CP, họ global, q = 0.01 | 0.807 | 0.532 | 0.827 | 19.8 | 0.2 | 0.992 | 0.0 | 14.9 |
| CP, họ global, q = 0.05 | 0.818 | 0.579 | 0.836 | 34.4 | 0.6 | 0.983 | 0.0 | 24.9 |
| CP, họ global, q = 0.1 (mới) | 0.826 | 0.619 | 0.843 | 45.9 | 1.4 | 0.970 | 0.0 | 33.2 |

q = 0,1 so với q = 0,05 (họ node), theo mạng (50 cặp): chênh ONMI trung bình +0.0124, thắng / thua 32 / 13, Wilcoxon hai phía p = 8.5e-06.

## Mạng protein (4 mạng)

| Cấu hình | ONMI có nhãn | ONF1 | Omega | Mức thuộc thêm (TB) | Sai (TB) | Tỉ lệ đúng | Sai trên mạng không chồng lấn (TB) | Đỉnh có thêm (TB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 | 0.412 | 0.094 | 0.096 | 933.5 | 909.0 | 0.026 | - | - |
| Pha I v3, bỏ Pha II | 0.485 | 0.061 | 0.115 | 0.0 | 0.0 | - | - | - |
| CP, họ node, q = 0.001 | 0.484 | 0.065 | 0.115 | 13.5 | 12.5 | 0.074 | - | 12.2 |
| CP, họ node, q = 0.01 | 0.485 | 0.067 | 0.115 | 36.2 | 33.8 | 0.069 | - | 32.8 |
| CP, họ node, q = 0.05 | 0.487 | 0.073 | 0.114 | 80.5 | 75.5 | 0.062 | - | 68.8 |
| CP, họ node, q = 0.1 (mới) | 0.487 | 0.077 | 0.113 | 117.8 | 110.8 | 0.059 | - | 96.8 |
| CP, họ global, q = 0.001 | 0.484 | 0.063 | 0.115 | 2.2 | 2.2 | 0.000 | - | 2.2 |
| CP, họ global, q = 0.01 | 0.483 | 0.063 | 0.115 | 6.8 | 6.0 | 0.111 | - | 6.5 |
| CP, họ global, q = 0.05 | 0.484 | 0.065 | 0.115 | 11.5 | 10.2 | 0.109 | - | 11.0 |
| CP, họ global, q = 0.1 (mới) | 0.484 | 0.065 | 0.115 | 15.0 | 13.8 | 0.083 | - | 13.8 |

## N = 5000 (6 mạng)

| Cấu hình | ONMI | ONF1 | Omega | Mức thuộc thêm (TB) | Sai (TB) | Tỉ lệ đúng | Sai trên mạng không chồng lấn (TB) | Đỉnh có thêm (TB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 | 0.473 | 0.268 | 0.539 | 3866.3 | 3794.7 | 0.019 | 2977.7 | - |
| Pha I v3, bỏ Pha II | 0.980 | 0.830 | 0.985 | 0.0 | 0.0 | - | 0.0 | - |
| CP, họ node, q = 0.001 | 0.988 | 0.915 | 0.991 | 33.3 | 0.2 | 0.995 | 0.0 | 33.3 |
| CP, họ node, q = 0.01 | 0.991 | 0.949 | 0.993 | 51.8 | 2.7 | 0.949 | 2.7 | 51.8 |
| CP, họ node, q = 0.05 | 0.989 | 0.953 | 0.993 | 91.8 | 29.8 | 0.675 | 26.7 | 90.5 |
| CP, họ node, q = 0.1 (mới) | 0.973 | 0.915 | 0.985 | 156.7 | 91.7 | 0.415 | 83.7 | 149.5 |
| CP, họ global, q = 0.001 | 0.985 | 0.888 | 0.989 | 22.5 | 0.0 | 1.000 | 0.0 | 22.5 |
| CP, họ global, q = 0.01 | 0.987 | 0.912 | 0.991 | 32.2 | 0.2 | 0.995 | 0.0 | 32.2 |
| CP, họ global, q = 0.05 | 0.991 | 0.940 | 0.993 | 45.2 | 0.5 | 0.989 | 0.0 | 45.2 |
| CP, họ global, q = 0.1 (mới) | 0.992 | 0.948 | 0.993 | 50.2 | 1.3 | 0.973 | 0.0 | 50.2 |

ONF1 lấy trung bình trên mạng có chồng lấn. Tỉ lệ đúng = 1 − tổng mức thuộc sai / tổng mức thuộc thêm; một mức thuộc thêm là sai khi đỉnh không thuộc cộng đồng thật giao nhiều nhất với cộng đồng Pha I (như `revision/phase2.py`). Đỉnh có thêm: số đỉnh nhận ít nhất một mức thuộc mới.
