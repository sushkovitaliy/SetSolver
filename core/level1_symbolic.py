from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import sympy as sp
from sympy.logic.boolalg import And, Or, Not, BooleanTrue, BooleanFalse, simplify_logic, SOPform

from core.parser import SetExpressionParser, ExprNode, SetVar, ConstSet, BinOp


@dataclass
class SimplificationResult:
    original_expr: str
    initial_fal: str
    minimized_fal: str
    simplified_set_expr: str
    is_hard_to_interpret: bool


class Level1SymbolicSolver:
    def __init__(self):
        self.parser = SetExpressionParser()

    def _ast_to_sympy(self, node: ExprNode, sym_map: Dict[str, sp.Symbol]):
        if isinstance(node, ConstSet):
            return BooleanFalse() if node.kind == 'EMPTY' else BooleanTrue()
        if isinstance(node, SetVar):
            if node.name not in sym_map:
                sym_map[node.name] = sp.Symbol(node.name)
            return sym_map[node.name]
        if isinstance(node, BinOp):
            left = self._ast_to_sympy(node.left, sym_map)
            right = self._ast_to_sympy(node.right, sym_map)
            if node.op == 'UNION':
                return Or(left, right)
            if node.op == 'INTERSECT':
                return And(left, right)
            if node.op == 'DIFF':
                return And(left, Not(right))
        raise ValueError(f"Неизвестный узел AST: {node}")

    def _sympy_to_set_str(self, expr) -> Tuple[str, bool]:
        """
        Обратный перевод ФАЛ в теоретико-множественное выражение.
        Возвращает (строка_выражения, флаг_трудноинтерпретируемой_ФАЛ).
        """
        if expr == BooleanFalse() or expr is False:
            return "∅", False
        if expr == BooleanTrue() or expr is True:
            return "Ω", False

        if isinstance(expr, sp.Symbol):
            return str(expr), False

        if isinstance(expr, Not):
            inner_str, _ = self._sympy_to_set_str(expr.args[0])
            return f"(Ω \\ {inner_str})", True

        if isinstance(expr, And):
            pos_parts = []
            neg_parts = []
            for arg in expr.args:
                if isinstance(arg, Not):
                    s, _ = self._sympy_to_set_str(arg.args[0])
                    neg_parts.append(s)
                else:
                    s, _ = self._sympy_to_set_str(arg)
                    pos_parts.append(s)

            # Случай ¬p & ¬q (трудноинтерпретируемая ФАЛ по статье)
            if not pos_parts:
                union_neg = " ∪ ".join(neg_parts)
                return f"Ω \\ ({union_neg})", True

            base = " ∩ ".join(pos_parts)
            if len(pos_parts) > 1 and neg_parts:
                base = f"({base})"

            if not neg_parts:
                return base, False
            if len(neg_parts) == 1:
                return f"{base} \\ {neg_parts[0]}", False
            return f"{base} \\ ({' ∪ '.join(neg_parts)})", False

        if isinstance(expr, Or):
            parts = []
            hard = False
            for arg in expr.args:
                s, h = self._sympy_to_set_str(arg)
                hard = hard or h
                if isinstance(arg, (And, Or)) and len(arg.args) > 1:
                    s = f"({s})"
                parts.append(s)
            return " ∪ ".join(parts), hard

        return str(expr), False

    def _parse_conditions(self, conditions_text: str, sym_map: Dict[str, sp.Symbol]):
        """
        Разбирает дополнительные условия вида:
        X = ∅, Y = Ω, X ⊂ Z (или X < Z)
        Возвращает словарь подстановок и булево ограничение для неполностью определённой ФАЛ.
        """
        subs = {}
        dont_cares_cond = BooleanFalse()
        if not conditions_text or not conditions_text.strip():
            return subs, dont_cares_cond

        for raw_cond in conditions_text.split(','):
            cond = raw_cond.strip()
            if not cond:
                continue
            if '=' in cond:
                left, right = [x.strip() for x in cond.split('=', 1)]
                if left in sym_map:
                    if right in ('∅', 'EMPTY'):
                        subs[sym_map[left]] = BooleanFalse()
                    elif right in ('Ω', 'UNIVERSE'):
                        subs[sym_map[left]] = BooleanTrue()
            elif '⊂' in cond or '<' in cond:
                sep = '⊂' if '⊂' in cond else '<'
                sub_name, sup_name = [x.strip() for x in cond.split(sep, 1)]
                if sub_name in sym_map and sup_name in sym_map:
                    # При X ⊂ Z набор (x=True, z=False) невозможен (безразличный набор)
                    dont_cares_cond = Or(
                        dont_cares_cond,
                        And(sym_map[sub_name], Not(sym_map[sup_name]))
                    )
        return subs, dont_cares_cond

    def simplify(self, expr_str: str, conditions_str: str = "") -> SimplificationResult:
        ast = self.parser.parse(expr_str)
        sym_map: Dict[str, sp.Symbol] = {}
        fal = self._ast_to_sympy(ast, sym_map)
        initial_fal_str = str(fal)

        subs, dont_cares = self._parse_conditions(conditions_str, sym_map)
        if subs:
            fal = fal.subs(subs)
            dont_cares = dont_cares.subs(subs)

        active_vars = [s for s in sym_map.values() if s not in subs]

        if not active_vars or dont_cares == BooleanFalse():
            min_fal = simplify_logic(fal, form='dnf')
        else:
            # Минимизация неполностью определённой ФАЛ (Куайн — Мак-Класки)
            minterms = []
            dc_terms = []
            n = len(active_vars)
            for mask in range(1 << n):
                assign = {active_vars[i]: bool((mask >> i) & 1) for i in range(n)}
                bits = [int(assign[v]) for v in active_vars]
                if bool(dont_cares.subs(assign)):
                    dc_terms.append(bits)
                elif bool(fal.subs(assign)):
                    minterms.append(bits)
            min_fal = SOPform(active_vars, minterms, dc_terms)

        set_str, is_hard = self._sympy_to_set_str(min_fal)
        return SimplificationResult(
            original_expr=expr_str,
            initial_fal=initial_fal_str,
            minimized_fal=str(min_fal),
            simplified_set_expr=set_str,
            is_hard_to_interpret=is_hard
        )

    def check_relation(self, expr1_str: str, expr2_str: str) -> str:
        """
        Определение отношения между двумя выражениями (Раздел 3 статьи):
        равны, подмножество, или отсутствие отношения в общем виде.
        """
        sym_map: Dict[str, sp.Symbol] = {}
        f1 = self._ast_to_sympy(self.parser.parse(expr1_str), sym_map)
        f2 = self._ast_to_sympy(self.parser.parse(expr2_str), sym_map)

        eq_check = simplify_logic(sp.Equivalent(f1, f2))
        if eq_check == BooleanTrue():
            return "F1 = F2 (множества тождественно равны)"

        sub_1_2 = simplify_logic(sp.Implies(f1, f2))
        if sub_1_2 == BooleanTrue():
            return "F1 ⊂ F2 (первое множество является подмножеством второго)"

        sub_2_1 = simplify_logic(sp.Implies(f2, f1))
        if sub_2_1 == BooleanTrue():
            return "F2 ⊂ F1 (второе множество является подмножеством первого)"

        disjoint = simplify_logic(Not(And(f1, f2)))
        if disjoint == BooleanTrue():
            return "F1 ∩ F2 = ∅ (множества не пересекаются)"

        return "В общем виде отношение не определено (зависит от состава элементов)"

    def check_membership(self, known_expr: str, is_member: bool, target_expr: str) -> str:
        """
        Задача 4 первого уровня: определить принадлежность элемента target_expr,
        если известна его принадлежность (или непринадлежность) known_expr.
        """
        sym_map: Dict[str, sp.Symbol] = {}
        f1 = self._ast_to_sympy(self.parser.parse(known_expr), sym_map)
        f2 = self._ast_to_sympy(self.parser.parse(target_expr), sym_map)

        premise = f1 if is_member else Not(f1)
        if simplify_logic(sp.Implies(premise, f2)) == BooleanTrue():
            return "Да, элемент гарантированно принадлежит целевому множеству (x ∈ F2)"
        if simplify_logic(sp.Implies(premise, Not(f2))) == BooleanTrue():
            return "Нет, элемент гарантированно НЕ принадлежит целевому множеству (x ∉ F2)"
        return "В общем виде определить невозможно (недостаточно данных)"
