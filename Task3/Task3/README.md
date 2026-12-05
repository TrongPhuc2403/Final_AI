# Task 3: Kakuro — Constraint Satisfaction Problem

```text
Task3/
├── models.py      # KakuroPuzzle (parse, runs, kiểm tra nghiệm)
├── solver.py      # KakuroSolver: GAC propagation, FC, backtracking, MRV/Degree/LCV, Recorder
├── generator.py   # sinh bảng có nghiệm
├── gui.py         # PyGame visualisation
├── main.py        # CLI: solve / --experiment / --gui
├── puzzles/       # bảng mẫu (định dạng: xem models.py)
├── tests/test_task3.py
└── results/       # CSV, biểu đồ, ảnh GUI
```

```bash
python Task3/main.py Task3/puzzles/sample_9x9.txt
python Task3/main.py --experiment
python Task3/main.py --evaluate      # đúng đắn/ổn định trên bảng ngẫu nhiên
python Task3/main.py --gui
python -m unittest discover -s Task3/tests -v
```

Để chạy **bảng của đề**: chép bảng vào `puzzles/<tên>.txt` theo định dạng (`#` ô đen, `.` ô trắng, `D\A` ô gợi ý: tổng dọc \ tổng ngang, ví dụ `16\`, `\7`, `16\7`).
Chi tiết nội dung báo cáo: [REPORT_TASK3.md](REPORT_TASK3.md).
