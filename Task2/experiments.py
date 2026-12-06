import csv
import os
from typing import Dict, List

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from Task2.models import TankBattleEnv
from Task2.search import AGENT_REGISTRY


def run_benchmark(depths: List[int] = None, max_steps: int = 30) -> List[Dict]:
    """
    Thực nghiệm so sánh 4 cấu hình thuật toán ở các độ sâu tìm kiếm khác nhau:
    - Thời gian thực thi trung bình mỗi nước đi (ms)
    - Số trạng thái được khám phá trung bình mỗi nước đi
    - Số nhánh được cắt tỉa trung bình (Alpha-Beta)
    - Độ sâu tìm kiếm đạt được
    """
    if depths is None:
        depths = [2, 3, 4]

    results: List[Dict] = []
    algo_keys = ['minimax', 'alphabeta', 'heuristic_minimax', 'heuristic_alphabeta']

    for d in depths:
        for key in algo_keys:
            env = TankBattleEnv(max_steps=max_steps)
            agent = AGENT_REGISTRY[key](max_depth=d)
            opponent = AGENT_REGISTRY['heuristic_alphabeta'](max_depth=2)

            total_time_ms = 0.0
            total_nodes = 0
            total_pruned = 0
            max_depth_seen = 0
            moves = 0

            while not TankBattleEnv.is_terminal(env.state):
                if env.state.turn == 1:
                    stats = agent.choose_action(env.state)
                    total_time_ms += stats.time_ms
                    total_nodes += stats.explored_states
                    total_pruned += stats.pruned_branches
                    max_depth_seen = max(max_depth_seen, stats.max_depth_reached)
                    moves += 1
                    env.step(stats.action)
                else:
                    opp_stats = opponent.choose_action(env.state)
                    env.step(opp_stats.action)

            avg_time = total_time_ms / max(1, moves)
            avg_nodes = total_nodes / max(1, moves)
            avg_pruned = total_pruned / max(1, moves)
            winner = 'P1' if TankBattleEnv.utility(env.state) > 0 else ('P2' if TankBattleEnv.utility(env.state) < 0 else 'Draw')

            results.append({
                'algorithm': agent.name,
                'algo_key': key,
                'depth': d,
                'moves': moves,
                'avg_time_ms': round(avg_time, 3),
                'avg_explored_states': round(avg_nodes, 2),
                'avg_pruned_branches': round(avg_pruned, 2),
                'max_depth_reached': max_depth_seen,
                'winner': winner,
                'p1_tank_hp': env.state.tank1.hp,
                'p1_base_hp': env.state.base1.hp,
                'p2_tank_hp': env.state.tank2.hp,
                'p2_base_hp': env.state.base2.hp,
            })

    return results


def run_head_to_head(depth: int = 3, max_steps: int = 50) -> List[Dict]:
    """Đấu đối kháng vòng tròn giữa 4 cấu hình thuật toán."""
    algo_keys = ['minimax', 'alphabeta', 'heuristic_minimax', 'heuristic_alphabeta']
    matches: List[Dict] = []

    for k1 in algo_keys:
        for k2 in algo_keys:
            if k1 == k2:
                continue
            env = TankBattleEnv(max_steps=max_steps)
            a1 = AGENT_REGISTRY[k1](max_depth=depth)
            a2 = AGENT_REGISTRY[k2](max_depth=depth)

            while not TankBattleEnv.is_terminal(env.state):
                act = a1.get_action(env.state) if env.state.turn == 1 else a2.get_action(env.state)
                env.step(act)

            u = TankBattleEnv.utility(env.state)
            winner = a1.name if u > 0 else (a2.name if u < 0 else 'Draw')
            matches.append({
                'p1': a1.name,
                'p2': a2.name,
                'depth': depth,
                'steps': env.state.step_count,
                'p1_tank_hp': env.state.tank1.hp,
                'p1_base_hp': env.state.base1.hp,
                'p2_tank_hp': env.state.tank2.hp,
                'p2_base_hp': env.state.base2.hp,
                'winner': winner,
            })
    return matches


def save_results(results: List[Dict], matches: List[Dict], out_dir: str):
    os.makedirs(out_dir, exist_ok=True)

    csv_path = os.path.join(out_dir, 'tank_battle_benchmark.csv')
    with open(csv_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)

    match_csv = os.path.join(out_dir, 'head_to_head_results.csv')
    with open(match_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(matches[0].keys()))
        writer.writeheader()
        writer.writerows(matches)

    # Vẽ biểu đồ so sánh thời gian thực thi và số trạng thái khám phá
    depths = sorted({r['depth'] for r in results})
    algos = [
        ('minimax', 'Minimax', '#e74c3c', 'o'),
        ('alphabeta', 'Alpha-Beta', '#3498db', 's'),
        ('heuristic_minimax', 'Heuristic Minimax', '#f39c12', '^'),
        ('heuristic_alphabeta', 'Heuristic Alpha-Beta', '#2ecc71', 'D'),
    ]

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    for key, label, col, marker in algos:
        sub = [r for r in results if r['algo_key'] == key]
        sub.sort(key=lambda x: x['depth'])
        axes[0].plot(depths, [x['avg_time_ms'] for x in sub], label=label, color=col, marker=marker, linewidth=2)
        axes[1].plot(depths, [x['avg_explored_states'] for x in sub], label=label, color=col, marker=marker, linewidth=2)

    axes[0].set_title('Average Decision Time per Move (ms)')
    axes[0].set_xlabel('Search Depth')
    axes[0].set_ylabel('Time (ms)')
    axes[0].set_xticks(depths)
    axes[0].grid(True, linestyle='--', alpha=0.5)
    axes[0].legend()

    axes[1].set_title('Average Explored States per Move')
    axes[1].set_xlabel('Search Depth')
    axes[1].set_ylabel('Explored States (Nodes)')
    axes[1].set_xticks(depths)
    axes[1].grid(True, linestyle='--', alpha=0.5)
    axes[1].legend()

    plt.tight_layout()
    chart_path = os.path.join(out_dir, 'algorithm_comparison.png')
    plt.savefig(chart_path, dpi=150)
    plt.close(fig)

    return csv_path, match_csv, chart_path
