import argparse
import os
import sys

# Đảm bảo import được package Task2 dù chạy từ thư mục gốc hay bên trong Task2/
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from Task2.agent_loader import load_agent
from Task2.experiments import run_benchmark, run_head_to_head, save_results
from Task2.models import TankBattleEnv


def run_cli_match(p1_id: str, p2_id: str, depth: int, max_steps: int):
    env = TankBattleEnv(max_steps=max_steps)
    a1 = load_agent(p1_id, max_depth=depth)
    a2 = load_agent(p2_id, max_depth=depth)

    print(f"=== TANK BATTLE: P1 ({a1.name}) vs P2 ({a2.name}) | depth={depth} ===")
    while not TankBattleEnv.is_terminal(env.state):
        pid = env.state.turn
        agent = a1 if pid == 1 else a2
        stats = agent.choose_action(env.state)
        env.step(stats.action)
        print(
            f"Step {env.state.step_count:2d} | P{pid} -> {stats.action:7s} "
            f"| nodes={stats.explored_states:5d} | pruned={stats.pruned_branches:4d} "
            f"| {stats.time_ms:6.2f} ms | HP=({env.state.tank1.hp}, {env.state.tank2.hp})"
        )

    u = TankBattleEnv.utility(env.state)
    winner = f"P1 ({a1.name})" if u > 0 else (f"P2 ({a2.name})" if u < 0 else "Draw")
    print(f"Ket qua: {winner} | HP cuoi: P1={env.state.tank1.hp}, P2={env.state.tank2.hp}")


def main():
    parser = argparse.ArgumentParser(description="Task 2: Tank Battle - Adversarial Search")
    parser.add_argument('--gui', action='store_true', help='Mo giao dien PyGame')
    parser.add_argument('--experiment', action='store_true', help='Chay thuc nghiem so sanh 4 thuat toan')
    parser.add_argument('--p1', type=str, default='heuristic_alphabeta', help='Thuat toan hoac file .py cho Player 1')
    parser.add_argument('--p2', type=str, default='minimax', help='Thuat toan hoac file .py cho Player 2')
    parser.add_argument('--depth', type=int, default=3, help='Do sau tim kiem (mac dinh: 3)')
    parser.add_argument('--steps', type=int, default=100, help='So buoc toi da cua tran dau')
    parser.add_argument('--map', type=str, default='arena', choices=['arena', 'battle_city', 'duel'], help='Chon ban do thi dau')
    parser.add_argument('--human', action='store_true', help='Nguoi choi dieu khien P1 trong giao dien PyGame')
    args = parser.parse_args()

    if args.experiment:
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
        print("Dang chay thuc nghiem so sanh 4 cau hinh thuat toan (depth 2, 3, 4)...")
        results = run_benchmark(depths=[2, 3, 4], max_steps=40)
        matches = run_head_to_head(depth=3, max_steps=60)
        csv_p, match_p, chart_p = save_results(results, matches, out_dir)
        print(f"Da luu ket qua benchmark: {csv_p}")
        print(f"Da luu ket qua doi khang: {match_p}")
        print(f"Da luu bieu do: {chart_p}")
        for r in results:
            print(
                f"d={r['depth']} | {r['algorithm']:20s} | "
                f"avg_time={r['avg_time_ms']:7.3f} ms | avg_nodes={r['avg_explored_states']:8.2f} | "
                f"pruned={r['avg_pruned_branches']:7.2f}"
            )
    elif args.gui:
        from Task2.gui import TankBattleGUI
        gui = TankBattleGUI(p1_id=args.p1, p2_id=args.p2, depth=args.depth, max_steps=args.steps, human_p1=args.human, map_name=args.map)
        gui.run()
    else:
        run_cli_match(args.p1, args.p2, args.depth, args.steps)


if __name__ == '__main__':
    main()
