import os
import sys
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from Task2.agent_loader import ExternalModuleAgent, load_agent
from Task2.models import BASE_INIT_HP, MAPS, TANK_INIT_HP, WALL_INIT_HP, TankBattleEnv
from Task2.search import (
    AlphaBetaAgent,
    HeuristicAlphaBetaAgent,
    HeuristicMinimaxAgent,
    MinimaxAgent,
)


class _InvalidActionStub:
    NAME = "InvalidStub"

    @staticmethod
    def get_action(state, player_id):
        return "INVALID_MOVE"


class TestTankBattleModel(unittest.TestCase):
    def test_initial_entities_and_legal_actions(self):
        for map_name, map_lines in MAPS.items():
            env = TankBattleEnv(map_lines=list(map_lines))
            st = env.state
            self.assertEqual(st.turn, 1, msg=map_name)
            self.assertEqual(st.tank1.hp, TANK_INIT_HP)
            self.assertEqual(st.tank2.hp, TANK_INIT_HP)
            self.assertEqual(st.base1.hp, BASE_INIT_HP)
            self.assertEqual(st.base2.hp, BASE_INIT_HP)
            legal = TankBattleEnv.get_legal_actions(st)
            self.assertTrue(set(legal).issubset({'MOVE_UP', 'MOVE_DOWN', 'MOVE_LEFT', 'MOVE_RIGHT', 'FIRE', 'STAY'}))
            self.assertIn('FIRE', legal)
            self.assertIn('STAY', legal)

    def test_bullet_stops_at_first_obstacle_within_3_cells(self):
        # Vật cản ở ô thứ 1 trước mặt (tường W1 ở (1, 3), tường W2 ở (1, 4)):
        # Đạn bay tối đa 3 ô nhưng phải dừng ngay tại W1, không xuyên qua W2.
        small_map = [
            "#######",
            "#A1WWZ#",
            "#....2#",
            "#######",
        ]
        env = TankBattleEnv(map_lines=small_map, max_steps=20)
        env.step('FIRE')
        wmap = env.state.wall_dict()
        self.assertEqual(wmap[(1, 3)], WALL_INIT_HP - 1)
        self.assertEqual(wmap[(1, 4)], WALL_INIT_HP)
        self.assertEqual(len(env.state.bullets), 0)

    def test_wall_3_hp_and_undo(self):
        small_map = [
            "#######",
            "#A1W.Z#",
            "#....2#",
            "#######",
        ]
        env = TankBattleEnv(map_lines=small_map, max_steps=20)
        self.assertEqual(env.state.wall_dict()[(1, 3)], WALL_INIT_HP)

        env.step('FIRE')
        self.assertEqual(env.state.wall_dict()[(1, 3)], 2)
        env.step('STAY')
        env.step('FIRE')
        self.assertEqual(env.state.wall_dict()[(1, 3)], 1)
        env.step('STAY')
        env.step('FIRE')
        self.assertNotIn((1, 3), env.state.wall_dict())

        self.assertTrue(env.undo())
        self.assertEqual(env.state.wall_dict()[(1, 3)], 1)

    def test_base_destruction_ends_game(self):
        small_map = [
            "#######",
            "#A1..Z#",
            "#....2#",
            "#######",
        ]
        env = TankBattleEnv(map_lines=small_map, max_steps=50)
        for i in range(9):
            env.step('FIRE')
            if i < 8:
                self.assertFalse(TankBattleEnv.is_terminal(env.state))
                env.step('STAY')
        self.assertTrue(TankBattleEnv.is_terminal(env.state))
        self.assertEqual(env.state.base2.hp, 0)
        self.assertGreater(TankBattleEnv.utility(env.state), 0)


class TestAdversarialSearch(unittest.TestCase):
    def test_minimax_alphabeta_equivalence_all_maps_and_depths(self):
        for map_name, map_lines in MAPS.items():
            for depth in (1, 2, 3):
                env = TankBattleEnv(map_lines=list(map_lines))
                # Kiểm tra cả lượt P1 (MAX) và lượt P2 (MIN) sau 1 nước đi
                for step_turn in (1, 2):
                    mm = MinimaxAgent(max_depth=depth)
                    ab = AlphaBetaAgent(max_depth=depth)
                    res_mm = mm.choose_action(env.state)
                    res_ab = ab.choose_action(env.state)
                    self.assertEqual(res_mm.value, res_ab.value, msg=f"{map_name} d={depth} turn={step_turn}")
                    self.assertLessEqual(res_ab.explored_states, res_mm.explored_states)
                    if depth >= 2:
                        self.assertGreater(res_ab.pruned_branches, 0)
                    env.step('FIRE')

    def test_heuristic_minimax_alphabeta_equivalence_all_maps(self):
        for map_name, map_lines in MAPS.items():
            for depth in (1, 2, 3):
                env = TankBattleEnv(map_lines=list(map_lines))
                env.step('MOVE_UP')
                env.step('FIRE')  # Tạo trạng thái giữa trận có đạn đang bay (turn=1)
                hmm = HeuristicMinimaxAgent(max_depth=depth)
                hab = HeuristicAlphaBetaAgent(max_depth=depth)
                res_hmm = hmm.choose_action(env.state)
                res_hab = hab.choose_action(env.state)
                self.assertAlmostEqual(res_hmm.value, res_hab.value, places=5, msg=f"{map_name} d={depth}")
                self.assertLessEqual(res_hab.explored_states, res_hmm.explored_states)

    def test_full_match_heuristic_beats_minimax_and_reset(self):
        env = TankBattleEnv(max_steps=60)
        p1 = HeuristicAlphaBetaAgent(max_depth=3)
        p2 = MinimaxAgent(max_depth=3)
        while not TankBattleEnv.is_terminal(env.state):
            act = p1.get_action(env.state) if env.state.turn == 1 else p2.get_action(env.state)
            env.step(act)
        self.assertTrue(TankBattleEnv.is_terminal(env.state))
        self.assertGreater(TankBattleEnv.utility(env.state), 0)
        self.assertGreater(len(p1.recent_positions), 0)
        p1.reset()
        self.assertEqual(len(p1.recent_positions), 0)

    def test_external_agent_loader_and_fallback(self):
        sample_path = os.path.join(ROOT_DIR, 'Task2', 'sample_agent.py')
        ext_file = load_agent(sample_path)
        ext_mod = load_agent('Task2.sample_agent')
        env = TankBattleEnv()
        legal = TankBattleEnv.get_legal_actions(env.state)
        self.assertIn(ext_file.choose_action(env.state).action, legal)
        self.assertIn(ext_mod.choose_action(env.state).action, legal)

        stub = ExternalModuleAgent(_InvalidActionStub())
        self.assertIn(stub.choose_action(env.state).action, legal)

    def test_gui_headless(self):
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
        from Task2.gui import TankBattleGUI
        gui = TankBattleGUI(p1_id='heuristic_alphabeta', p2_id='minimax', depth=2, max_steps=10)
        gui.step_ai_turn()
        gui.draw_header()
        gui.draw_board()
        gui.draw_sidebar()
        for k in ('p1_minimax', 'p2_alphabeta', 'depth_2', 'map_battle_city', 'map_duel', 'map_arena', 'spd_1', 'ctrl_reset'):
            gui._handle_click(gui.ui_rects[k].center)
            gui.draw_sidebar()
        self.assertEqual(gui.env.state.step_count, 0)
        self.assertEqual(len(gui.agent1.recent_positions), 0)
        self.assertEqual(len(gui.agent2.recent_positions), 0)


if __name__ == '__main__':
    unittest.main()
