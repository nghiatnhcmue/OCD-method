# Pha II trên đồ thị null, lõi Pha I v3

Cập nhật 2026-11-16 15:00. Như `results/revision/null/SUMMARY.md` (ξ ~ Gamma, 20 đồ thị null mỗi mạng, CCM khớp lại trên từng đồ thị null, cùng seed), nhưng lõi và phủ lấy từ Pha I v3 và thêm α = q = 0,1. Mọi mức thuộc được thêm trên đồ thị null đều sai.

Đối chiếu với lượt cũ:

- lfrw_n1000_mut0.3_muw0.3_on0_omx_seed1: lõi v3 trùng lõi cũ, số với α, q ≤ 0,05 trùng lượt cũ
- lfrw_n5000_mut0.3_muw0.3_on0_omx_seed1: lõi v3 trùng lõi cũ, số với α, q ≤ 0,05 trùng lượt cũ
- collins2007: lõi v3 khác lõi cũ (78 so với 75 lõi), không đối chiếu
- KT1_997000100_INJ: lõi v3 trùng lõi cũ, số với α, q ≤ 0,05 trùng lượt cũ

## Tỉ lệ p ≤ α trên mọi cặp (u, j) với u không thuộc lõi K_j

| Mạng | Số đỉnh | Số lõi | Số đồ thị | p chuẩn α = 0,001 / 0,01 / 0,05 / 0,1 | compound Poisson |
|---|---:|---:|---:|---|---|
| lfrw_n1000_mut0.3_muw0.3_on0_omx_seed1 | 1000 | 32 | 20 | 0.0120 / 0.0332 / 0.0780 / 0.1186 | 0.0005 / 0.0070 / 0.0433 / 0.0927 |
| lfrw_n5000_mut0.3_muw0.3_on0_omx_seed1 | 5000 | 166 | 20 | 0.0298 / 0.0504 / 0.0742 / 0.0869 | 0.0008 / 0.0091 / 0.0459 / 0.0760 |
| collins2007 | 1622 | 78 | 20 | 0.0138 / 0.0196 / 0.0273 / 0.0325 | 0.0005 / 0.0056 / 0.0189 / 0.0281 |
| KT1_997000100_INJ | 1000 | 38 | 20 | 0.0132 / 0.0351 / 0.0814 / 0.1232 | 0.0005 / 0.0076 / 0.0448 / 0.0941 |

## Mức thuộc sai trên mỗi đồ thị null

Mỗi ô: số mức thuộc sai trung bình / lớn nhất; trong ngoặc là tỉ lệ đỉnh nhận ít nhất một mức thuộc sai (trung bình trên các đồ thị null). Với BH theo đỉnh và mọi giả thuyết đều đúng, tỉ lệ này không vượt q.

| Mạng | p chuẩn, node, 0,001 | CP node 0.001 | CP node 0.01 | CP node 0.05 | CP node 0.1 | CP global 0.001 | CP global 0.01 | CP global 0.05 | CP global 0.1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| lfrw_n1000_mut0.3_muw0.3_on0_omx_seed1 | 116.0 / 132 (10.84%) | 0.1 / 1 (0.01%) | 3.2 / 6 (0.32%) | 26.4 / 36 (2.57%) | 63.1 / 83 (5.82%) | 0.0 / 0 (0.00%) | 0.0 / 0 (0.00%) | 0.0 / 0 (0.00%) | 0.0 / 0 (0.00%) |
| lfrw_n5000_mut0.3_muw0.3_on0_omx_seed1 | 10978.6 / 11234 (81.98%) | 2.4 / 6 (0.05%) | 31.1 / 40 (0.62%) | 189.3 / 214 (3.59%) | 430.6 / 494 (7.62%) | 0.0 / 0 (0.00%) | 0.0 / 0 (0.00%) | 0.1 / 1 (0.00%) | 0.1 / 1 (0.00%) |
| collins2007 | 1125.7 / 1168 (48.57%) | 0.7 / 3 (0.04%) | 6.7 / 13 (0.41%) | 41.0 / 64 (2.45%) | 100.0 / 132 (5.67%) | 0.0 / 0 (0.00%) | 0.0 / 0 (0.00%) | 0.0 / 0 (0.00%) | 0.0 / 0 (0.00%) |
| KT1_997000100_INJ | 142.2 / 167 (13.26%) | 0.2 / 2 (0.03%) | 4.5 / 8 (0.45%) | 30.1 / 44 (2.94%) | 67.8 / 90 (6.29%) | 0.0 / 0 (0.00%) | 0.0 / 0 (0.00%) | 0.0 / 0 (0.00%) | 0.1 / 1 (0.01%) |
