# Final_AI — Đồ án cuối kỳ Nhập môn Trí tuệ nhân tạo

Huong dan cai dat, chay demo, xem ket qua thuc nghiem va mo notebook cua ba task. Chay cac lenh tu thu muc goc repository.

## Cấu trúc thư mục

```text
Final_AI/
|-- README.md
|-- requirement.txt
|-- report.pdf
|-- demo.txt
|-- Task1/
|-- Task2/
`-- Task3/
```


## Cài đặt

Yêu cầu Python 3.10 trở lên. Tạo môi trường ảo để cài thư viện riêng cho dự án:

**Windows PowerShell**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirement.txt
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirement.txt
```

Các thư viện trực tiếp trong `requirement.txt`:

- `python-sat>=1.8.dev1`: PySAT và solver Glucose3 cho Task 1.
- `matplotlib>=3.7.0`: biểu đồ thực nghiệm.
- `pygame>=2.5.0`: giao diện Task 2 và Task 3.

PySAT dùng nhánh phát hành rolling development; không đổi ràng buộc thành `python-sat>=1.8.0`, vì phiên bản đó khiến pip không tìm được bản phù hợp.

## Task 1 — N-Queens, Logic mệnh đề và Local Search

**Yêu cầu 1 — Mô hình hóa Logic mệnh đề và CNF**

```powershell
python Task1/main.py --n 4
```

Kết quả thể hiện nghiệm SAT, 16 biến ứng với bàn cờ 4×4 và số mệnh đề. Phần ánh xạ ô thành biến và sinh ràng buộc nằm trong `Task1/sat_solver.py`.

**Yêu cầu 2 — Giải bằng Glucose3 và khảo sát kích thước N**

```powershell
python Task1/main.py --n 4
python Task1/main.py --n 8
python Task1/main.py --n 20
```

Số liệu đã lưu: [SAT CSV](Task1/results/sat_results.csv) · [biểu đồ SAT](Task1/results/sat_performance.png).

**Yêu cầu 3 — So sánh Min-Conflicts chuẩn và heuristic đề xuất**

```powershell
python Task1/main.py --n 8
python Task1/main.py --n 16
```

Mỗi lần chạy in kết quả hai thuật toán Min-Conflicts cùng kết quả SAT. Xem nhiều lượt thử tại [Min-Conflicts CSV](Task1/results/min_conflicts_results.csv) và [biểu đồ so sánh](Task1/results/min_conflicts_comparison.png).

**Chạy lại toàn bộ thực nghiệm Task 1** (sẽ cập nhật CSV và biểu đồ):

```powershell
python Task1/main.py --experiment
```

Notebook có outputs và biểu đồ: [Task1_demo.ipynb](Task1/Task1_demo.ipynb).

## Task 2 — Tank Battle và Adversarial Search

**Yêu cầu 1 — Mô hình Zero-Sum Game và luật chơi**

Chạy một trận trên CLI để quan sát hành động, lượt, HP và kết quả:

```powershell
python Task2/main.py --p1 minimax --p2 alphabeta --depth 3 --steps 40
```

Mô hình state, action, transition và utility nằm trong `Task2/models.py`.

**Yêu cầu 2 — So sánh bốn cấu hình tìm kiếm**

```powershell
python Task2/main.py --experiment
```

Xem kết quả hiện có: [benchmark CSV](Task2/results/tank_battle_benchmark.csv), [head-to-head CSV](Task2/results/head_to_head_results.csv), [biểu đồ thuật toán](Task2/results/algorithm_comparison.png). Chạy lệnh thực nghiệm sẽ cập nhật các tệp này.

**Yêu cầu 3 — GUI PyGame và tích hợp agent bên ngoài**

Người chơi P1 đấu với AI P2:

```powershell
python Task2/main.py --gui --human --p2 heuristic_alphabeta --depth 3
```

Phím người chơi: `W/A/S/D` di chuyển, `F` bắn, `Q` đứng yên. Để chạy AI đấu AI:

```powershell
python Task2/main.py --gui --p1 heuristic_alphabeta --p2 minimax --depth 3
```

Để thử agent Python mẫu đấu với AI:

```powershell
python Task2/main.py --p1 Task2/sample_agent.py --p2 heuristic_alphabeta --depth 3 --steps 40
```

Các agent tích hợp sẵn: `minimax`, `alphabeta`, `heuristic_minimax`, `heuristic_alphabeta`.

Notebook có outputs và biểu đồ: [Task2_demo.ipynb](Task2/Task2_demo.ipynb).

## Task 3 — Kakuro và Constraint Satisfaction Problem

**Yêu cầu 1 — Mô hình hóa Kakuro thành CSP**

```powershell
python Task3/main.py Task3/puzzles/official_9x9.txt
```

Chương trình in nghiệm, thống kê tìm kiếm và trạng thái hợp lệ.

**Yêu cầu 2 — Constraint Propagation, Backtracking và heuristic**

Chạy từng cấu hình trên puzzle chính thức:

```powershell
python Task3/main.py Task3/puzzles/official_9x9.txt --config "Backtracking (plain)"
python Task3/main.py Task3/puzzles/official_9x9.txt --config "BT + Forward Checking + MRV"
python Task3/main.py Task3/puzzles/official_9x9.txt --config "BT + AC (GAC)"
python Task3/main.py Task3/puzzles/official_9x9.txt --config "BT + AC + MRV"
python Task3/main.py Task3/puzzles/official_9x9.txt --config "BT + AC + MRV/Degree + LCV"
```

Chạy benchmark tất cả cấu hình bằng `python Task3/main.py --experiment`. Xem [Kakuro CSV](Task3/results/kakuro_results.csv) và [biểu đồ cấu hình](Task3/results/kakuro_comparison.png). Đánh giá bảng ngẫu nhiên bằng:

```powershell
python Task3/main.py --evaluate
```

Kết quả đánh giá: [kakuro_evaluation.csv](Task3/results/kakuro_evaluation.csv).

**Yêu cầu 3 — GUI trực quan hóa quá trình giải**

```powershell
python Task3/main.py Task3/puzzles/official_9x9.txt --gui
```

Phím GUI: `→` tiến từng bước, `Space` chạy/dừng, `R` khởi động lại, `1–5` đổi cấu hình, `↑/↓` đổi tốc độ, `N` sang puzzle tiếp theo, `Esc` thoát.

Notebook có outputs và biểu đồ: [Task3_demo.ipynb](Task3/Task3_demo.ipynb).

## Kiểm thử

Chạy riêng bộ kiểm thử của từng task:

```powershell
python -m unittest discover -s Task1/tests -v
python -m unittest discover -s Task2/tests -v
python -m unittest discover -s Task3/tests -v
```

## Lưu ý khi chạy thực nghiệm và notebook

- Các lệnh `--experiment` và Task 3 `--evaluate` chạy lại phép đo và cập nhật các tệp trong thư mục `results/`; nếu chỉ cần trình bày, mở CSV/biểu đồ đã có.
- Ba notebook demo đã lưu outputs trong tất cả code cell, bao gồm các biểu đồ. Không chọn **Clear All Outputs** trước khi nộp.
