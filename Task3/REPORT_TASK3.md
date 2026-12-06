# Nội dung báo cáo — Task 3: Kakuro (CSP)

## 1. Mô hình CSP
- **Variables**: mỗi ô trắng $X_{r,c}$.
- **Domains**: $\{1,\dots,9\}$, lưu dạng bitmask 9 bit.
- **Constraints**: mỗi *run* (dãy ô trắng liên tiếp) là một ràng buộc n-ary: các ô **khác nhau đôi một** và **tổng = số gợi ý**. Mỗi ô thuộc tối đa 2 run (ngang, dọc).

## 2. Constraint Propagation
Với run độ dài $n$, tổng $s$: tính trước các tập chữ số hợp lệ `combos(n, s)`. Khi *revise* một run, thuật toán lọc các tổ hợp còn khả thi theo miền hiện tại, rồi DFS nhỏ để tìm hỗ trợ cho từng ô và xóa các giá trị không có hỗ trợ (Generalised Arc Consistency). Các run chia sẻ ô được đưa lại vào hàng đợi (kiểu AC-3) tới khi ổn định; miền rỗng ⇒ thất bại.

## 3. Backtracking Search + heuristic (Lecture 08)
- **MRV** (miền nhỏ nhất), **Degree** (phá hòa: nhiều ô chưa gán chung run nhất), **LCV** (giá trị loại ít lựa chọn của láng giềng nhất).
- Kiểm tra tiến (Forward Checking) và AC được so sánh với backtracking thuần.

## 4. Thực nghiệm (`python Task3/main.py --experiment`, giới hạn 20 s/lần)
Thử nghiệm cấu hình trên các puzzle mẫu và puzzle sinh ngẫu nhiên 6x6, 9x9, 12x12, 15x15. Bảng dưới đây tổng hợp các lần chạy đã lưu trong `results/kakuro_results.csv`.

| Puzzle | Config | Result | Nodes | Backtracks | Time (ms) |
|---|---|:-:|--:|--:|--:|
| hard_12x12 | Backtracking (plain) | timeout | 11718495 | 11718495 | 20000.40 |
| hard_12x12 | BT + Forward Checking + MRV | solved | 107221 | 107150 | 834.30 |
| hard_12x12 | BT + AC (GAC) | solved | 321 | 250 | 252.59 |
| hard_12x12 | BT + AC + MRV | solved | 73 | 2 | 241.05 |
| hard_12x12 | BT + AC + MRV/Degree + LCV | solved | 71 | 0 | 239.96 |
| hard_15x15 | Backtracking (plain) | timeout | 11108223 | 11108223 | 20000.28 |
| hard_15x15 | BT + Forward Checking + MRV | solved | 242 | 156 | 2.89 |
| hard_15x15 | BT + AC (GAC) | solved | 108 | 22 | 553.45 |
| hard_15x15 | BT + AC + MRV | timeout | 14085 | 14085 | 20195.55 |
| hard_15x15 | BT + AC + MRV/Degree + LCV | solved | 88 | 2 | 654.48 |
| sample_6x6 | Backtracking (plain) | solved | 170 | 158 | 0.25 |
| sample_6x6 | BT + Forward Checking + MRV | solved | 13 | 1 | 0.28 |
| sample_6x6 | BT + AC (GAC) | solved | 12 | 0 | 1.75 |
| sample_6x6 | BT + AC + MRV | solved | 12 | 0 | 1.57 |
| sample_6x6 | BT + AC + MRV/Degree + LCV | solved | 12 | 0 | 2.94 |
| sample_9x9 | Backtracking (plain) | solved | 84275 | 84236 | 117.88 |
| sample_9x9 | BT + Forward Checking + MRV | solved | 85 | 46 | 0.80 |
| sample_9x9 | BT + AC (GAC) | solved | 39 | 0 | 9.46 |
| sample_9x9 | BT + AC + MRV | solved | 39 | 0 | 12.19 |
| sample_9x9 | BT + AC + MRV/Degree + LCV | solved | 39 | 0 | 11.48 |

![So sánh](results/kakuro_comparison.png)

**Nhận xét**: backtracking thuần không giải được các bảng 12x12/15x15 trong 20 s; AC giảm số nút từ hàng triệu xuống vài chục – vài trăm. Trên 15x15, AC + MRV không có Degree/LCV bị timeout, còn AC + MRV/Degree + LCV giải được (88 nút), cho thấy phá hòa và sắp giá trị quan trọng. FC + MRV nhanh trên 15x15 nhưng cần nhiều nút hơn trên 12x12. AC tốn thời gian mỗi nút nhiều hơn (Python thuần).

### 4.1. Puzzle thử thách được cung cấp trong đề
Puzzle 9x9 từ trang 5 của đề được lưu tại `puzzles/official_9x9.txt` và có unit test riêng. Với cấu hình AC + MRV/Degree + LCV, solver giải được 48 ô trắng qua 26 runs; nghiệm được xác minh bằng `is_solution`.

| Cấu hình | Nghiệm hợp lệ | Nodes | Backtracks | Thời gian (ms) |
|---|:---:|---:|---:|---:|
| Backtracking (plain) | timeout | 14077593 | 14077593 | 20000.19 |
| BT + Forward Checking + MRV | True | 115 | 67 | 1.45 |
| BT + AC (GAC) | True | 49 | 1 | 198.33 |
| BT + AC + MRV | True | 48 | 0 | 196.27 |
| BT + AC + MRV/Degree + LCV | True | 48 | 0 | 195.43 |

Puzzle có 9x9 ô, 48 biến trắng và 26 runs. Test riêng xác nhận cấu trúc puzzle và tính hợp lệ của nghiệm. Thời gian phụ thuộc máy và tải hệ thống.

## 5. Giao diện (PyGame)
`python Task3/main.py --gui` — hiển thị miền ứng viên (chữ nhỏ), giá trị đã gán, ô vừa bị cắt miền (vàng), bước backtrack (đỏ); phím SPACE/→/R/↑↓/N/1–5. Ảnh dưới đây cho thấy giao diện trên puzzle đề.

![Giao diện puzzle đề 9x9](results/gui_official_9x9.png)

![GUI](results/gui_solved.png)

## 6. Đánh giá tính đúng đắn, ổn định, hiệu quả (`python Task3/main.py --evaluate`)
Cấu hình tốt nhất (AC + MRV/Degree + LCV) trên 20 bảng ngẫu nhiên mỗi cỡ; mọi nghiệm được kiểm tra độc lập bằng `is_solution` (khác nhau đôi một, tổng đúng).

| Kích thước | Số bảng | Giải được | Nghiệm hợp lệ | Nút trung vị | Nút max | Thời gian trung vị (ms) | Thời gian max (ms) |
|---|--:|--:|--:|--:|--:|--:|--:|
| 6x6 | 20 | 20 | 20 | 16.5 | 19 | 9.46 | 37.47 |
| 8x8 | 20 | 20 | 20 | 26.0 | 38 | 72.48 | 767.75 |
| 10x10 | 20 | 20 | 20 | 48.5 | 3132 | 142.53 | 3543.57 |
| 12x12 | 20 | 20 | 20 | 66.0 | 209 | 145.51 | 681.25 |

- **Đúng đắn**: 80/80 bảng ngẫu nhiên giải được và đều hợp lệ; puzzle chính thức trong đề cũng có nghiệm hợp lệ. 7 unit test bao gồm kiểm tra puzzle đề đều pass.
- **Ổn định**: số nút trung vị thấp (≤ 66), có ngoại lệ hiếm (10x10 max 3 132 nút ≈ 2.8 s).
- **Hiệu quả**: so với backtracking thuần (timeout ở 12x12), lan truyền ràng buộc giảm nút hàng nghìn lần.

## 7. Hình minh họa quá trình giải
![Lan truyền ban đầu](results/gui_propagation_start.png)
![Đang giải](results/gui_progress.png)
![Đã giải 12x12](results/gui_hard12_solved.png)
