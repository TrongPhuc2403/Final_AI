# Task 2: Adversarial Search - Tank Battle

## 1. Cấu trúc thư mục (Object-Oriented Design)

```text
Task2/
├── models.py          # TankInfo, TankState, TankBattleEnv (mô hình Zero-Sum Game)
├── heuristics.py      # basic_evaluation và tactical_heuristic
├── search.py          # BaseAdversarialAgent, MinimaxAgent, AlphaBetaAgent, HeuristicMinimaxAgent, HeuristicAlphaBetaAgent
├── agent_loader.py    # Nạp thuật toán nội bộ hoặc file .py từ nhóm khác
├── sample_agent.py    # File mẫu minh họa tích hợp agent ngoài
├── experiments.py     # Chạy benchmark 4 cấu hình và xuất CSV + biểu đồ Matplotlib
├── gui.py             # Giao diện PyGame trực quan (AI vs AI và Người chơi vs AI)
├── main.py            # Điểm chạy CLI (--gui, --experiment, --p1, --p2, --depth)
├── tests/
│   └── test_task2.py  # Unit tests
└── results/
    ├── tank_battle_benchmark.csv
    ├── head_to_head_results.csv
    ├── algorithm_comparison.png
    └── gui_tank_battle.png
```

## 2. Cách chạy chương trình (từ thư mục gốc `Final_AI/`)

```bash
# Mở giao diện PyGame (mặc định: Heuristic Alpha-Beta vs Minimax, depth=3)
python Task2/main.py --gui

# Chế độ Người chơi (P1) đấu với AI (P2)
python Task2/main.py --gui --human --p2 heuristic_alphabeta --depth 3

# Đấu đối kháng trên CLI hoặc tích hợp file .py của nhóm khác
python Task2/main.py --p1 Task2/sample_agent.py --p2 heuristic_alphabeta --depth 3

# Chạy toàn bộ thực nghiệm và xuất CSV + biểu đồ
python Task2/main.py --experiment

# Chạy unit tests
python -m unittest discover -s Task2/tests -v
```

## 3. Tích hợp thuật toán từ nhóm khác
Tạo một file `.py` định nghĩa biến `NAME` (tùy chọn) và hàm `get_action(state, player_id)` trả về một trong 6 hành động chuẩn (`MOVE_UP`, `MOVE_DOWN`, `MOVE_LEFT`, `MOVE_RIGHT`, `FIRE`, `STAY`), sau đó truyền đường dẫn file vào `--p1` hoặc `--p2`. Xem ví dụ tại [sample_agent.py](sample_agent.py).

Chi tiết nội dung đưa vào báo cáo: [REPORT_TASK2.md](REPORT_TASK2.md).
