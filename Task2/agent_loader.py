import importlib
import importlib.util
import os
import sys
import time
from typing import Any

from Task2.models import TankBattleEnv, TankState
from Task2.search import AGENT_REGISTRY, BaseAdversarialAgent, SearchStats


class ExternalModuleAgent(BaseAdversarialAgent):
    """Bộ bọc cho phép tích hợp thuật toán từ file .py hoặc module của nhóm khác."""

    def __init__(self, module_obj: Any, label: str = "External Agent"):
        super().__init__(name=getattr(module_obj, 'NAME', label), max_depth=1)
        self.module_obj = module_obj

    def _search_root(self, state: TankState):
        act = self._invoke(state)
        return act, 0.0

    def _invoke(self, state: TankState) -> str:
        legal = TankBattleEnv.get_legal_actions(state)
        if not legal:
            return 'STAY'

        if hasattr(self.module_obj, 'choose_action'):
            res = self.module_obj.choose_action(state)
            act = res.action if isinstance(res, SearchStats) else str(res)
        elif hasattr(self.module_obj, 'get_action'):
            try:
                act = self.module_obj.get_action(state, state.turn)
            except TypeError:
                try:
                    act = self.module_obj.get_action(state.turn, state)
                except TypeError:
                    act = self.module_obj.get_action(state)
        else:
            act = 'STAY'

        return act if act in legal else legal[0]

    def choose_action(self, state: TankState) -> SearchStats:
        t0 = time.perf_counter()
        act = self._invoke(state)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchStats(
            action=act,
            value=0.0,
            explored_states=1,
            pruned_branches=0,
            max_depth_reached=1,
            time_ms=elapsed_ms,
        )


def load_agent(identifier: str, max_depth: int = 3) -> BaseAdversarialAgent:
    """
    Nạp agent từ:
    1. Tên cấu hình có sẵn: minimax, alphabeta, heuristic_minimax, heuristic_alphabeta
    2. Đường dẫn file .py của nhóm khác (chứa hàm get_action hoặc class Agent)
    3. Tên module Python hợp lệ
    """
    key = identifier.strip().lower()
    if key in AGENT_REGISTRY:
        return AGENT_REGISTRY[key](max_depth=max_depth)

    if identifier.endswith('.py') or os.path.sep in identifier or '/' in identifier or os.path.exists(identifier):
        file_path = os.path.abspath(identifier)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Khong tim thay file agent: {identifier}")
        mod_name = os.path.splitext(os.path.basename(file_path))[0]
        file_dir = os.path.dirname(file_path)
        if file_dir not in sys.path:
            sys.path.insert(0, file_dir)
        spec = importlib.util.spec_from_file_location(mod_name, file_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return ExternalModuleAgent(mod, label=mod_name)

    mod = importlib.import_module(identifier)
    return ExternalModuleAgent(mod, label=identifier)
