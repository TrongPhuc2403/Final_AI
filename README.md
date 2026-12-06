# Final_AI — 503043 Introduction to AI

Đồ án cuối kỳ môn **Nhập môn Trí tuệ nhân tạo (503043 – Introduction to AI)**, Khoa Công nghệ Thông tin, Trường Đại học Tôn Đức Thắng.

---

## Cấu trúc dự án

```text
Final_AI/
├── Task1/              # Task 1: Local Search & Propositional Logic (N-Queen Problem)
│   ├── models.py
│   ├── sat_solver.py
│   ├── min_conflicts.py
│   ├── experiments.py
│   ├── main.py
│   ├── tests/
│   ├── results/
│   ├── README.md
│   └── REPORT_TASK3.md
├── Task2/              # Task 2 (Đang cập nhật)
├── Task3/              # Task 3: Constraint Satisfaction Problems (Kakuro)
│   ├── models.py
│   ├── solver.py
│   ├── generator.py
│   ├── gui.py
│   ├── main.py
│   ├── puzzles/
│   ├── tests/
│   ├── results/
│   └── README.md
├── requirement.txt     # Danh sách thư viện Python cần thiết
├── report.pdf          # Báo cáo tổng hợp đồ án
├── demo.txt            # Hướng dẫn / liên kết demo
└── README.md           # Tài liệu tổng quan dự án
```

---

## Cài đặt môi trường

Yêu cầu Python 3.10+ (tương thích macOS / Windows / Linux).

```bash
pip install -r requirement.txt
```

Các thư viện chính trong `requirement.txt`:
- `python-sat` (PySAT; chứa bộ giải SAT `Glucose3`)
- `matplotlib>=3.7.0` (vẽ biểu đồ thực nghiệm)
- `pygame` (giao diện Task 3)

---

## Task 1: Local Search & Propositional Logic — N-Queen Problem

- **Trạng thái**: Đã hoàn thiện
- **Thành viên phụ trách**: Hoàn
- **Chi tiết tài liệu**: Xem [Task1/README.md](Task1/README.md)

### Nội dung đã triển khai (theo chuẩn OOP)
1. **Mô hình hóa Propositional Logic & chuyển đổi CNF** ([Task1/sat_solver.py](Task1/sat_solver.py)):
   - Gán biến logic $X_{r,c} \leftrightarrow r \cdot N + c + 1$ cho mỗi ô $(r, c)$ trên bàn cờ $N \times N$.
   - Sinh tự động các mệnh đề CNF cho ràng buộc hàng (ít nhất 1 & nhiều nhất 1 quân hậu), cột (nhiều nhất 1), đường chéo chính và đường chéo phụ (nhiều nhất 1).
2. **Giải bằng PySAT (`Glucose3`)** ([Task1/sat_solver.py](Task1/sat_solver.py)):
   - Thực nghiệm với $N \in \{4, 6, 8, 10, 12, 16, 20, 25, 30, 40, 50, 60\}$, thống kê số biến, số mệnh đề CNF và thời gian thực thi ([Task1/results/sat_results.csv](Task1/results/sat_results.csv), [Task1/results/sat_performance.png](Task1/results/sat_performance.png)).
3. **Thuật toán Min-Conflicts & Heuristic đề xuất** ([Task1/min_conflicts.py](Task1/min_conflicts.py)):
   - Cài đặt `StandardMinConflictsSolver` (Lecture 08 — chọn cột xung đột ngẫu nhiên đều) với đếm xung đột tăng dần $O(1)$.
   - Đề xuất `MaxConflictMinConflictsSolver` (**Max-Conflict + 1-Step Tabu**): ưu tiên chọn cột có nhiều xung đột nhất và tránh chọn lại cột vừa sửa ở bước liền trước để hạn chế lặp chu trình 2 bước.
   - Kết quả thực nghiệm (20 lượt thử/mỗi $N$ với $N \in \{8, 16, 32, 50, 100, 150, 200\}$): heuristic đề xuất giảm **20% – 61%** số bước trung bình ở mọi kích thước được thử. Thời gian trung bình thấp hơn ở $N=8$ đến $150$, nhưng cao hơn nhẹ ở $N=200$ (10.392 ms so với 10.126 ms); tỉ lệ thành công ở $N=16$ là 95% so với 100% của bản chuẩn ([Task1/results/min_conflicts_results.csv](Task1/results/min_conflicts_results.csv), [Task1/results/min_conflicts_comparison.png](Task1/results/min_conflicts_comparison.png)).

### Cách chạy Task 1
```bash
# Chạy demo nhanh với N = 8
python Task1/main.py --n 8

# Chạy toàn bộ thực nghiệm và xuất CSV + biểu đồ
python Task1/main.py --experiment

# Chạy unit tests
python -m unittest discover -s Task1/tests -v
```

---

## Task 2

- **Trạng thái**: Chưa hoàn thiện *(để trống — sẽ cập nhật sau)*

---

## Task 3

- **Trạng thái**: Đã có solver CSP, giao diện Kakuro, puzzle mẫu và unit tests, bao gồm puzzle thử thách từ đề.
- **Chi tiết**: Xem [Task3/README.md](Task3/README.md) và [Task3/REPORT_TASK3.md](Task3/REPORT_TASK3.md).
- **Chạy từ thư mục gốc**: `python Task3/main.py --gui`; kiểm thử bằng `python -m unittest discover -s Task3/tests -v`.
