# Báo cáo Task 2: Tank Battle - Adversarial Search

## 1. Mô hình hóa trò chơi tổng bằng không (Zero-Sum Game)

Trò chơi **Tank Battle** được mô hình hóa theo đúng đặc tả đề bài thành bài toán tìm kiếm đối kháng hai người chơi tổng bằng không (Zero-Sum Game):

- **Players**: $\mathcal{P} = \{1 \text{ (MAX)}, 2 \text{ (MIN)}\}$, lần lượt luân phiên hành động theo từng chu kỳ.
- **Entities & HP**:
  - **Tank**: HP khởi tạo $= 6$, sát thương mỗi lần trúng đạn $= 1$.
  - **Base** (căn cứ của mỗi bên): HP khởi tạo $= 9$, sát thương mỗi lần trúng đạn $= 1$.
  - **Wall** (tường gạch): HP khởi tạo $= 3$, mất $1$ HP mỗi lần trúng đạn và bị phá hủy khi $\text{HP} \le 0$.
- **Game State ($s \in \mathcal{S}$)**: Lưu trữ bất biến bởi `TankState`, gồm vị trí và hướng nòng của hai xe tăng, HP của hai căn cứ, bản đồ HP các bức tường, danh sách đạn đang bay (`BulletInfo`), lượt đi hiện tại và số bước.
- **Actions ($A(s)$)**: Gồm đúng $6$ hành động: `MOVE_UP`, `MOVE_DOWN`, `MOVE_LEFT`, `MOVE_RIGHT`, `FIRE`, `STAY`.
- **Transition Function ($T(s, a) \rightarrow s'$)**: Thực hiện hành động của xe tăng (di chuyển 1 ô và đổi hướng, bắn đạn hoặc đứng yên), sau đó xử lý toàn bộ đạn di chuyển từng ô một với tốc độ **$3$ ô mỗi chu kỳ**, kiểm tra va chạm với tường, xe tăng hoặc căn cứ ngay sau mỗi ô di chuyển.
- **Terminal States**: Trận đấu kết thúc khi một trong hai **Tank** hoặc **Base** bị phá hủy ($\text{HP} \le 0$), hoặc đạt giới hạn bước.
- **Utility Function ($U(s)$)** (theo góc nhìn Player 1 - MAX): $+10000 - 0.5 \times \text{step}$ nếu P2 thua; $-10000 + 0.5 \times \text{step}$ nếu P1 thua; hoặc chênh lệch điểm máu $200 \times (\text{Tank}_1 - \text{Tank}_2) + 140 \times (\text{Base}_1 - \text{Base}_2)$.

---

## 2. Bốn cấu hình thuật toán triển khai

1. **Minimax Search (`MinimaxAgent`)**: Duyệt cây trò chơi đến độ sâu `max_depth` với hàm đánh giá cơ bản `basic_evaluation`.
2. **Alpha-Beta Search (`AlphaBetaAgent`)**: Kết hợp cắt tỉa $\alpha\text{-}\beta$ trên cùng hàm đánh giá `basic_evaluation`.
3. **Heuristic Minimax Search (`HeuristicMinimaxAgent`)**: Minimax kết hợp `tactical_heuristic` (HP Tank/Base, tia ngắm thẳng trong tầm 3 ô, né đạn đang bay và khoảng cách tiếp cận mục tiêu).
4. **Heuristic Minimax Search with Alpha-Beta Pruning (`HeuristicAlphaBetaAgent`)**: Kết hợp `tactical_heuristic`, cắt tỉa $\alpha\text{-}\beta$ và **Move Ordering**.

---

## 3. Kết quả thực nghiệm so sánh 4 cấu hình

Dữ liệu trích xuất từ [`results/tank_battle_benchmark.csv`](results/tank_battle_benchmark.csv) và biểu đồ [`results/algorithm_comparison.png`](results/algorithm_comparison.png):

| Depth | Thuật toán | Thời gian TB/nước (ms) | Số trạng thái khám phá TB | Số nhánh cắt tỉa TB |
|---:|---|---:|---:|---:|
| 2 | Minimax | 0.361 | 31.00 | 0.00 |
| 2 | Alpha-Beta | 0.225 | 15.05 | 15.95 |
| 2 | Heuristic Minimax | 0.481 | 26.85 | 0.00 |
| 2 | Heuristic Alpha-Beta | 0.550 | 18.75 | 8.45 |
| 3 | Minimax | 2.099 | 152.55 | 0.00 |
| 3 | Alpha-Beta | 0.688 | 44.40 | 34.85 |
| 3 | Heuristic Minimax | 2.178 | 128.85 | 0.00 |
| 3 | Heuristic Alpha-Beta | 1.384 | 76.10 | 22.25 |
| 4 | Minimax | 7.578 | 804.15 | 0.00 |
| 4 | Alpha-Beta | 1.122 | 102.00 | 134.80 |
| 4 | Heuristic Minimax | 12.012 | 797.95 | 0.00 |
| 4 | Heuristic Alpha-Beta | 3.920 | 201.10 | 162.00 |

### Nhận xét
- Ở độ sâu `d = 4`, **Alpha-Beta** giảm số trạng thái khám phá từ `804.15` xuống `102.00` (giảm **87.3%**) và nhanh hơn **6.8 lần** so với Minimax chuẩn (`7.578 ms` $\rightarrow$ `1.122 ms`).
- **Heuristic Alpha-Beta** (kèm Move Ordering và bộ đệm BFS `@lru_cache`) giảm số trạng thái từ `797.95` xuống còn `201.10` (giảm **74.8%**) và nhanh hơn **3.1 lần** (`12.012 ms` $\rightarrow$ `3.920 ms`), đồng thời đánh bại tuyệt đối cả `Minimax` lẫn `Alpha-Beta` ở cả 2 vai trò P1 và P2.
