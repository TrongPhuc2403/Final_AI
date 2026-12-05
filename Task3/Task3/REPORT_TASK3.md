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
Bảng được sinh tự động (bảng 6x6, 9x9, 12x12, 15x15 sinh ngẫu nhiên, đảm bảo có nghiệm; **chưa phải bảng phức tạp trong đề**).

| Puzzle | Config | Solved | Nodes | Backtracks | Time (ms) |
|---|---|:-:|--:|--:|--:|
| hard_12x12 | Backtracking (plain) | timeout | 14028795 | 14028795 | 20000.43 |
| hard_12x12 | BT + Forward Checking + MRV | True | 107221 | 107150 | 793.86 |
| hard_12x12 | BT + AC (GAC) | True | 321 | 250 | 206.72 |
| hard_12x12 | BT + AC + MRV | True | 73 | 2 | 211.03 |
| hard_12x12 | BT + AC + MRV/Degree + LCV | True | 71 | 0 | 191.54 |
| hard_15x15 | Backtracking (plain) | timeout | 13990410 | 13990410 | 20000.27 |
| hard_15x15 | BT + Forward Checking + MRV | True | 242 | 156 | 2.6 |
| hard_15x15 | BT + AC (GAC) | True | 108 | 22 | 409.0 |
| hard_15x15 | BT + AC + MRV | timeout | 22742 | 22742 | 20237.58 |
| hard_15x15 | BT + AC + MRV/Degree + LCV | True | 88 | 2 | 467.65 |
| sample_6x6 | Backtracking (plain) | True | 170 | 158 | 0.2 |
| sample_6x6 | BT + Forward Checking + MRV | True | 13 | 1 | 0.12 |
| sample_6x6 | BT + AC (GAC) | True | 12 | 0 | 1.21 |
| sample_6x6 | BT + AC + MRV | True | 12 | 0 | 1.49 |
| sample_6x6 | BT + AC + MRV/Degree + LCV | True | 12 | 0 | 1.43 |
| sample_9x9 | Backtracking (plain) | True | 84275 | 84236 | 102.58 |
| sample_9x9 | BT + Forward Checking + MRV | True | 85 | 46 | 0.7 |
| sample_9x9 | BT + AC (GAC) | True | 39 | 0 | 7.91 |
| sample_9x9 | BT + AC + MRV | True | 39 | 0 | 8.89 |
| sample_9x9 | BT + AC + MRV/Degree + LCV | True | 39 | 0 | 9.64 |

![So sánh](results/kakuro_comparison.png)

**Nhận xét**: backtracking thuần không giải được bảng 12x12/15x15 trong 20 s; AC giảm số nút từ hàng triệu xuống vài chục – vài trăm. Trên 15x15, AC + MRV không có Degree/LCV bị timeout, còn AC + MRV/Degree + LCV giải được (88 nút), cho thấy phá hòa và sắp giá trị quan trọng. FC + MRV rất nhanh trên 15x15 nhưng dao động nhiều giữa các bảng (107 221 nút trên 12x12). AC tốn thời gian mỗi nút nhiều hơn (Python thuần).

## 5. Giao diện (PyGame)
`python Task3/main.py --gui` — hiển thị miền ứng viên (chữ nhỏ), giá trị đã gán, ô vừa bị cắt miền (vàng), bước backtrack (đỏ); phím SPACE/→/R/↑↓/N/1–5.

![GUI](results/gui_solved.png)

## 6. Đánh giá tính đúng đắn, ổn định, hiệu quả (`python Task3/main.py --evaluate`)
Cấu hình tốt nhất (AC + MRV/Degree + LCV) trên 20 bảng ngẫu nhiên mỗi cỡ; mọi nghiệm được kiểm tra độc lập bằng `is_solution` (khác nhau đôi một, tổng đúng).

| Kích thước | Số bảng | Giải được | Nghiệm hợp lệ | Nút trung vị | Nút max | Thời gian trung vị (ms) | Thời gian max (ms) |
|---|--:|--:|--:|--:|--:|--:|--:|
| 6x6 | 20 | 20 | 20 | 16.5 | 19 | 7.69 | 29.84 |
| 8x8 | 20 | 20 | 20 | 26.0 | 38 | 56.94 | 565.76 |
| 10x10 | 20 | 20 | 20 | 48.5 | 3132 | 111.42 | 2836.12 |
| 12x12 | 20 | 20 | 20 | 66.0 | 209 | 118.11 | 519.77 |

- **Đúng đắn**: 80/80 bảng giải được và đều hợp lệ; 6 unit test (tổ hợp, parse, mọi cấu hình, bảng vô nghiệm, nhiều seed) đều pass.
- **Ổn định**: số nút trung vị thấp (≤ 66), có ngoại lệ hiếm (10x10 max 3 132 nút ≈ 2.8 s).
- **Hiệu quả**: so với backtracking thuần (timeout ở 12x12), lan truyền ràng buộc giảm nút hàng nghìn lần.

## 7. Hình minh họa quá trình giải
![Lan truyền ban đầu](results/gui_propagation_start.png)
![Đang giải](results/gui_progress.png)
![Đã giải 12x12](results/gui_hard12_solved.png)
