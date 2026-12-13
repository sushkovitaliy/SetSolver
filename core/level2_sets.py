from typing import Dict, Set
from core.parser import SetExpressionParser, ExprNode, SetVar, ConstSet, BinOp
from core.level1_symbolic import Level1SymbolicSolver


class Level2SetSolver:
    def __init__(self, universe_ids: Set[int], inverted_index: Dict[str, Set[int]]):
        """
        :param universe_ids: множество всех ID объектов в БД (Ω)
        :param inverted_index: словарь {'ИВТИ': {1, 2, 5}, 'Очная': {1, 2, 3}, ...}
        """
        self.universe = set(universe_ids)
        self.index = {k: set(v) for k, v in inverted_index.items()}
        self.parser = SetExpressionParser()
        self.symbolic = Level1SymbolicSolver()

    def _eval_ast(self, node: ExprNode) -> Set[int]:
        if isinstance(node, ConstSet):
            return set() if node.kind == 'EMPTY' else set(self.universe)
        if isinstance(node, SetVar):
            if node.name not in self.index:
                raise KeyError(f"Множество '{node.name}' не найдено в инверсном индексе БД.")
            return set(self.index[node.name])
        if isinstance(node, BinOp):
            left = self._eval_ast(node.left)
            right = self._eval_ast(node.right)
            if node.op == 'UNION':
                return left | right
            if node.op == 'INTERSECT':
                return left & right
            if node.op == 'DIFF':
                return left - right
        raise ValueError(f"Неизвестный узел AST: {node}")

    def execute_query(self, expr_str: str) -> dict:
        """
        Выполняет теоретико-множественный запрос:
        1. Символьно упрощает выражение (Уровень 1).
        2. Вычисляет результирующее множество ID на инверсном индексе (Уровень 2).
        """
        simp = self.symbolic.simplify(expr_str)
        ast = self.parser.parse(simp.simplified_set_expr)
        result_ids = sorted(self._eval_ast(ast))
        return {
            "original_query": expr_str,
            "simplified_query": simp.simplified_set_expr,
            "fal": simp.minimized_fal,
            "result_ids": result_ids,
            "count": len(result_ids),
        }

    def find_concrete_relation(self, expr1_str: str, expr2_str: str) -> str:
        """
        Определение отношения между двумя конкретными множествами (Уровень 2).
        """
        s1 = self._eval_ast(self.parser.parse(expr1_str))
        s2 = self._eval_ast(self.parser.parse(expr2_str))

        if s1 == s2:
            return f"Множества равны (F1 = F2), мощность = {len(s1)}"
        if s1 < s2:
            return f"F1 является строгим подмножеством F2 (F1 ⊂ F2): {len(s1)} из {len(s2)} элементов"
        if s2 < s1:
            return f"F2 является строгим подмножеством F1 (F2 ⊂ F1): {len(s2)} из {len(s1)} элементов"
        inter = s1 & s2
        if not inter:
            return "Множества не пересекаются (F1 ∩ F2 = ∅)"
        return f"Множества находятся в общем положении (пересечение содержит {len(inter)} эл.: {sorted(inter)})"
