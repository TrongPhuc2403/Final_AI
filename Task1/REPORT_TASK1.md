# Nội dung Báo cáo — Task 1: Local Search & Propositional Logic (N-Queen Problem)

*(Tài liệu tổng hợp nội dung giải thích thuật toán, bảng số liệu thực nghiệm và hình ảnh minh họa để đưa trực tiếp vào `report.pdf`)*

---

## 1. Kiến trúc Hướng đối tượng (OOP Design)

Hệ thống được thiết kế theo nguyên lý lập trình hướng đối tượng với cấu trúc phân tầng rõ ràng:

- **`NQueensBoard` (`models.py`)**: Đóng gói trạng thái bàn cờ $N \times N$ dưới dạng mảng 1 chiều `queens[col] = row` (mỗi cột chứa đúng 1 quân hậu), cung cấp các phương thức kiểm tra hợp lệ `is_valid()`, đếm tổng số cặp xung đột `count_total_conflicts()` và hiển thị bàn cờ `format_board()`.
- **`NQueensSolver` (`models.py`)**: Lớp trừu tượng (Abstract Base Class) định nghĩa giao diện thống nhất `solve(n: int) -> SolveResult` cho mọi bộ giải.
- **`PropositionalNQueensEncoder` & `GlucoseSATSolver` (`sat_solver.py`)**: Đóng gói quá trình ánh xạ biến logic, khám phá ràng buộc, chuyển đổi CNF và gọi bộ giải `Glucose3` từ thư viện `PySAT`.
- **`BaseMinConflictsSolver`, `StandardMinConflictsSolver`, `MaxConflictMinConflictsSolver` (`min_conflicts.py`)**: Áp dụng Template Method Pattern — lớp cơ sở cài đặt cơ chế đếm xung đột tăng dần $O(1)$ và chọn giá trị tối thiểu, các lớp con chỉ cài đặt chiến lược chọn biến `_select_variable(...)`.

---

## 2. Mô hình hóa bài toán N-Queen bằng Propositional Logic & Chuyển đổi CNF

### 2.1. Thành phần mô hình Propositional Logic
Với bàn cờ kích thước $N \times N$ ($N \ge 4$):
- **Tập biến mệnh đề**: Mỗi ô $(r, c)$ ($0 \le r, c < N$) ứng với một biến Boolean $X_{r,c} \in \{\text{True}, \text{False}\}$:
  - $X_{r,c} = \text{True}$: Có một quân hậu đặt tại hàng $r$, cột $c$.
  - $X_{r,c} = \text{False}$: Ô $(r, c)$ trống.
- **Ánh xạ sang chỉ số biến DIMACS (1-based)**:
  $$\text{var}(r, c) = r \cdot N + c + 1 \in \{1, 2, \dots, N^2\}$$
  Tổng số biến mệnh đề là $N^2$.

### 2.2. Thuật toán khám phá ràng buộc (Constraint Discovery)
Hai quân hậu tấn công nhau khi và chỉ khi chúng nằm trên cùng một hàng, cùng một cột, cùng một đường chéo chính ($r - c = \text{const}$) hoặc cùng một đường chéo phụ ($r + c = \text{const}$). Thuật toán duyệt tuần tự từng nhóm hình học:

1. **Ràng buộc theo hàng** ($\forall r \in \{0, \dots, N-1\}$):
   - *Ít nhất một quân hậu trên mỗi hàng*: $\bigvee_{c=0}^{N-1} X_{r,c}$.
   - *Nhiều nhất một quân hậu trên mỗi hàng*: $\forall\, 0 \le c_1 < c_2 < N,\; \neg(X_{r,c_1} \land X_{r,c_2})$.
2. **Ràng buộc theo cột** ($\forall c \in \{0, \dots, N-1\}$):
   - *Nhiều nhất một quân hậu trên mỗi cột*: $\forall\, 0 \le r_1 < r_2 < N,\; \neg(X_{r_1,c} \land X_{r_2,c})$.
   - *(Nhờ có $N$ hàng đều chứa $\ge 1$ quân hậu và mỗi cột chứa $\le 1$ quân hậu, theo nguyên lý Dirichlet mỗi cột cũng tự động có đúng 1 quân hậu.)*
3. **Ràng buộc đường chéo chính** ($\forall d \in \{-(N-2), \dots, N-2\}$):
   - Gom tất cả các ô $(r, c)$ thỏa $r - c = d$ và $0 \le r, c < N$. Với mọi cặp ô phân biệt $(r_1, c_1), (r_2, c_2)$ trong nhóm: $\neg(X_{r_1,c_1} \land X_{r_2,c_2})$.
4. **Ràng buộc đường chéo phụ** ($\forall s \in \{1, \dots, 2N-3\}$):
   - Gom tất cả các ô $(r, c)$ thỏa $r + c = s$ và $0 \le r, c < N$. Với mọi cặp ô phân biệt $(r_1, c_1), (r_2, c_2)$ trong nhóm: $\neg(X_{r_1,c_1} \land X_{r_2,c_2})$.

### 2.3. Quy trình chuyển đổi sang dạng chuẩn hội (CNF)
- Mọi ràng buộc **ít nhất một** đã có sẵn dạng tuyển (disjunction) của $N$ literal dương:
  $$(X_{r,0} \lor X_{r,1} \lor \dots \lor X_{r,N-1})$$
- Mọi ràng buộc **loại trừ lẫn nhau** (at-most-one) dạng $\neg(A \land B)$ được chuyển sang CNF bằng **Luật De Morgan**:
  $$\neg(X_{r_1,c_1} \land X_{r_2,c_2}) \equiv (\neg X_{r_1,c_1} \lor \neg X_{r_2,c_2})$$
  Mỗi cặp xung đột sinh ra đúng 1 mệnh đề 2-literal.
- **Tổng số mệnh đề CNF theo $N$**:
  $$C(N) = N + 2N\binom{N}{2} + 4\sum_{k=2}^{N-1}\binom{k}{2} + 2\binom{N}{2} = O(N^3)$$

---

## 3. Thực nghiệm với PySAT (`Glucose3`)

Thử nghiệm với $N$ tăng dần từ $4$ đến $60$:

| $N$ | Số biến ($N^2$) | Số mệnh đề CNF | Thời gian mã hóa (ms) | Thời gian giải Glucose3 (ms) | Tổng thời gian (ms) | Hợp lệ |
|---:|---:|---:|---:|---:|---:|:---:|
| 4 | 16 | 80 | 0.084 | 0.034 | 0.251 | True |
| 6 | 36 | 296 | 0.087 | 0.087 | 0.311 | True |
| 8 | 64 | 736 | 0.132 | 0.043 | 0.424 | True |
| 10 | 100 | 1,480 | 0.407 | 0.154 | 0.979 | True |
| 12 | 144 | 2,608 | 0.642 | 0.090 | 1.676 | True |
| 16 | 256 | 6,336 | 2.806 | 1.612 | 6.058 | True |
| 20 | 400 | 12,560 | 1.823 | 5.688 | 11.912 | True |
| 25 | 625 | 24,825 | 3.251 | 7.429 | 17.614 | True |
| 30 | 900 | 43,240 | 6.076 | 9.189 | 27.720 | True |
| 40 | 1,600 | 103,520 | 38.859 | 5.390 | 75.086 | True |
| 50 | 2,500 | 203,400 | 29.288 | 268.600 | 352.002 | True |
| 60 | 3,600 | 352,880 | 83.537 | 42.046 | 202.495 | True |

![Biểu đồ hiệu năng Glucose3](results/sat_performance.png)

**Nhận xét**: Số mệnh đề CNF tăng nhanh theo bậc ba $O(N^3)$ (từ 80 mệnh đề ở $N=4$ lên 352,880 mệnh đề ở $N=60$). `Glucose3` giải rất nhanh với $N \le 40$ (dưới 7 ms thời gian giải), tuy nhiên khi $N$ lớn hơn, chi phí sinh và nạp hàng trăm nghìn mệnh đề tăng đáng kể.

---

## 4. Thuật toán Min-Conflicts & Heuristic đề xuất

### 4.1. Min-Conflicts tiêu chuẩn (Lecture 08)
- **Biểu diễn**: Mỗi cột có đúng 1 quân hậu (`queens[c] = r`), loại bỏ hoàn toàn xung đột cột ngay từ đầu.
- **Đếm xung đột $O(1)$**: Duy trì 3 mảng đếm `row_counts[r]`, `main_diag_counts[r - c + N - 1]`, `anti_diag_counts[r + c]`.
- **Chọn biến**: Chọn ngẫu nhiên đều một cột đang có xung đột $> 0$.
- **Chọn giá trị**: Di chuyển quân hậu ở cột đó tới hàng có số xung đột nhỏ nhất (phá đồng hạng ngẫu nhiên).

### 4.2. Heuristic chọn biến đề xuất: Max-Conflict + 1-Step Tabu
Thay vì chọn ngẫu nhiên đều một cột đang xung đột:
1. **Max-Conflict**: Chọn cột đang có **số lượng xung đột cao nhất** (phá đồng hạng ngẫu nhiên). Việc ưu tiên sửa quân hậu gây nhiều xung đột nhất giúp triệt tiêu nhiều vi phạm ràng buộc trong một bước, rút ngắn đường đi tới nghiệm.
2. **1-Step Tabu**: Loại cột vừa được di chuyển ở bước ngay trước đó khỏi tập ứng viên (nếu còn ít nhất 1 cột xung đột khác), giúp tránh hiện tượng dao động cục bộ qua lại giữa 2 cột (2-cycle).

### 4.3. So sánh thực nghiệm (20 lượt thử ghép cặp/mỗi $N$, `max_steps=5000`)

| $N$ | Thuật toán | Tỉ lệ thành công | Số bước TB | Trung vị bước | Thời gian TB (ms) |
|---:|---|---:|---:|---:|---:|
| 8 | Standard Min-Conflicts | 90.0% | 44.17 | 26.5 | 0.156 |
| 8 | Max-Conflict + Tabu (Đề xuất) | 90.0% | 25.56 | 13.5 | 0.105 |
| 16 | Standard Min-Conflicts | 100.0% | 100.35 | 74.0 | 0.491 |
| 16 | Max-Conflict + Tabu (Đề xuất) | 95.0% | 39.16 | 35.0 | 0.241 |
| 32 | Standard Min-Conflicts | 100.0% | 103.00 | 99.0 | 0.859 |
| 32 | Max-Conflict + Tabu (Đề xuất) | 100.0% | 60.10 | 47.0 | 0.615 |
| 50 | Standard Min-Conflicts | 100.0% | 112.90 | 110.0 | 1.485 |
| 50 | Max-Conflict + Tabu (Đề xuất) | 100.0% | 71.40 | 69.5 | 1.151 |
| 100 | Standard Min-Conflicts | 100.0% | 137.35 | 119.5 | 3.448 |
| 100 | Max-Conflict + Tabu (Đề xuất) | 100.0% | 105.50 | 101.5 | 3.156 |
| 150 | Standard Min-Conflicts | 100.0% | 190.90 | 178.0 | 6.587 |
| 150 | Max-Conflict + Tabu (Đề xuất) | 100.0% | 128.80 | 126.5 | 5.410 |
| 200 | Standard Min-Conflicts | 100.0% | 202.75 | 195.5 | 10.126 |
| 200 | Max-Conflict + Tabu (Đề xuất) | 100.0% | 162.25 | 158.5 | 10.392 |

![So sánh Standard vs Max-Conflict + Tabu Min-Conflicts](results/min_conflicts_comparison.png)

---

## 5. Hình ảnh minh họa lời giải ($N = 8$)

![Minh họa lời giải N=8](results/solution_n8.png)
