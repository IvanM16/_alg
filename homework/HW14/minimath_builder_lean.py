#!/usr/bin/env python3
"""
MiniMath-Ext & Lean 4 Formalization Scaffolding Generator
Covers:
1. Untyped Lambda Calculus (De Bruijn Indices) + Lean 4 codegen & tactics
2. Hilbert's Foundations of Geometry (Incidence, Order/Betweenness, Congruence)
3. MiniMath Continuation Suite (Algebra, Propositional Logic, Epsilon-Delta Calculus)
"""

import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import Union, Optional


# ==============================================================================
# PART 1: LAMBDA CALCULUS (DE BRUIJN INDICES) & SYMBOLIC EVALUATOR
# ==============================================================================

@dataclass(frozen=True)
class Var:
    idx: int
    def __repr__(self) -> str:
        return f"#{self.idx}"
    def to_lean(self) -> str:
        return f"(.var {self.idx})"

@dataclass(frozen=True)
class Abs:
    body: 'Term'
    def __repr__(self) -> str:
        return f"(λ. {self.body})"
    def to_lean(self) -> str:
        return f"(.abs {self.body.to_lean()})"

@dataclass(frozen=True)
class App:
    fn: 'Term'
    arg: 'Term'
    def __repr__(self) -> str:
        return f"({self.fn} {self.arg})"
    def to_lean(self) -> str:
        return f"(.app {self.fn.to_lean()} {self.arg.to_lean()})"

Term = Union[Var, Abs, App]


def shift(d: int, c: int, t: Term) -> Term:
    """Shift free variables >= cutoff c by d."""
    if isinstance(t, Var):
        return Var(t.idx + d) if t.idx >= c else t
    elif isinstance(t, Abs):
        return Abs(shift(d, c + 1, t.body))
    elif isinstance(t, App):
        return App(shift(d, c, t.fn), shift(d, c, t.arg))
    raise TypeError(f"Unknown term: {t}")


def subst(j: int, s: Term, t: Term) -> Term:
    """Substitute variable j with term s in term t: [j -> s]t."""
    if isinstance(t, Var):
        return s if t.idx == j else t
    elif isinstance(t, Abs):
        return Abs(subst(j + 1, shift(1, 0, s), t.body))
    elif isinstance(t, App):
        return App(subst(j, s, t.fn), subst(j, s, t.arg))
    raise TypeError(f"Unknown term: {t}")


def beta_step(t: Term) -> Optional[Term]:
    """Single-step normal-order beta reduction."""
    if isinstance(t, App):
        if isinstance(t.fn, Abs):
            return shift(-1, 0, subst(0, shift(1, 0, t.arg), t.fn.body))
        fn_step = beta_step(t.fn)
        if fn_step is not None:
            return App(fn_step, t.arg)
        arg_step = beta_step(t.arg)
        if arg_step is not None:
            return App(t.fn, arg_step)
        return None
    elif isinstance(t, Abs):
        body_step = beta_step(t.body)
        return Abs(body_step) if body_step is not None else None
    return None


def eval_normal(t: Term, max_steps: int = 1000) -> Term:
    """Evaluate to beta-normal form."""
    curr = t
    for _ in range(max_steps):
        nxt = beta_step(curr)
        if nxt is None:
            return curr
        curr = nxt
    raise RuntimeError("Max reduction steps exceeded (possible non-terminating term)")


# Church Numerals & Combinators
def church_numeral(n: int) -> Term:
    body: Term = Var(0)
    for _ in range(n):
        body = App(Var(1), body)
    return Abs(Abs(body))

CHURCH_SUCC = Abs(Abs(Abs(App(Var(1), App(App(Var(2), Var(1)), Var(0))))))
CHURCH_ADD = Abs(Abs(Abs(Abs(App(App(Var(3), Var(1)), App(App(Var(2), Var(1)), Var(0)))))))
CHURCH_MUL = Abs(Abs(Abs(App(Var(2), App(Var(1), Var(0))))))


# ==============================================================================
# PART 2: LEAN 4 MODULE GENERATORS (ZERO-MATHLIB)
# ==============================================================================

def build_lambda_module() -> str:
    c1 = church_numeral(1)
    c2 = church_numeral(2)
    succ_one = App(CHURCH_SUCC, c1)
    assert eval_normal(succ_one) == c2

    return f"""/-
  MiniMath-Ext: Untyped Lambda Calculus with De Bruijn Indices
  Core definitions, shift/subst operations, beta-reduction, and automated reduction tactic.
-/

namespace MiniMath.Lambda

inductive Term : Type
  | var : Nat → Term
  | abs : Term → Term
  | app : Term → Term → Term
  deriving Repr, DecidableEq

def shift (d : Int) (c : Nat) : Term → Term
  | .var k => if k ≥ c then .var (Int.toNat (k + d)) else .var k
  | .abs t => .abs (shift d (c + 1) t)
  | .app t₁ t₂ => .app (shift d c t₁) (shift d c t₂)

def subst (j : Nat) (s : Term) : Term → Term
  | .var k => if k == j then s else .var k
  | .abs t => .abs (subst (j + 1) (shift 1 0 s) t)
  | .app t₁ t₂ => .app (subst j s t₁) (subst j s t₂)

def betaSubst (body arg : Term) : Term :=
  shift (-1) 0 (subst 0 (shift 1 0 arg) body)

inductive BetaStep : Term → Term → Prop
  | beta (body arg : Term) : BetaStep (.app (.abs body) arg) (betaSubst body arg)
  | appL {{t₁ t₁' t₂ : Term}} : BetaStep t₁ t₁' → BetaStep (.app t₁ t₂) (.app t₁' t₂)
  | appR {{t₁ t₂ t₂' : Term}} : BetaStep t₂ t₂' → BetaStep (.app t₁ t₂) (.app t₁ t₂')
  | abs  {{t t' : Term}} : BetaStep t t' → BetaStep (.abs t) (.abs t')

inductive MultiBeta : Term → Term → Prop
  | refl (t : Term) : MultiBeta t t
  | step {{t₁ t₂ t₃ : Term}} : BetaStep t₁ t₂ → MultiBeta t₂ t₃ → MultiBeta t₁ t₃

macro "solve_beta" : tactic => `(tactic|
  repeat (first
    | apply MultiBeta.refl
    | apply MultiBeta.step (BetaStep.beta _ _)
    | apply MultiBeta.step (BetaStep.abs _)
    | apply MultiBeta.step (BetaStep.appL _)
    | apply MultiBeta.step (BetaStep.appR _)
    | dsimp [betaSubst, shift, subst]))

-- Proof 1: Identity combinator I = λ. #0 reduces (I x) →β x
example (x : Term) : BetaStep (.app (.abs (.var 0)) x) x := by
  have h := BetaStep.beta (.var 0) x
  simp [betaSubst, subst, shift] at h
  exact h

-- Proof 2: Church Numeral SUCC 1 →β* 2 (Auto-generated from Python)
theorem church_succ_one :
    MultiBeta
      {succ_one.to_lean()}
      {c2.to_lean()} := by
  solve_beta

end MiniMath.Lambda
"""


LEAN_HILBERT_MODULE = """/-
  MiniMath-Ext: Hilbert's Foundations of Geometry (Incidence, Order, Congruence)
  Formal axiomatization and foundational theorems without Mathlib.
-/

namespace MiniMath.HilbertGeometry

class HilbertPlane where
  Point : Type
  Line : Type
  On : Point → Line → Prop
  Between : Point → Point → Point → Prop
  SegCong : Point → Point → Point → Point → Prop

  -- Group I: Axioms of Incidence
  I1_line_exists : ∀ A B : Point, A ≠ B → ∃ l : Line, On A l ∧ On B l
  I2_line_unique : ∀ (A B : Point) (l₁ l₂ : Line),
    A ≠ B → On A l₁ → On B l₁ → On A l₂ → On B l₂ → l₁ = l₂
  I3_two_points_on_line : ∀ l : Line, ∃ A B : Point, A ≠ B ∧ On A l ∧ On B l
  I3_three_noncollinear : ∃ A B C : Point, A ≠ B ∧ B ≠ C ∧ A ≠ C ∧
    ∀ l : Line, ¬(On A l ∧ On B l ∧ On C l)

  -- Group II: Axioms of Order (Betweenness)
  II1_between_symm : ∀ A B C : Point, Between A B C → Between C B A
  II1_between_distinct : ∀ A B C : Point, Between A B C → A ≠ B ∧ B ≠ C ∧ A ≠ C
  II1_between_collinear : ∀ A B C : Point, Between A B C → ∃ l : Line, On A l ∧ On B l ∧ On C l
  II2_extend_segment : ∀ A B : Point, A ≠ B → ∃ C : Point, Between A B C
  II3_at_most_one_between : ∀ A B C : Point, Between A B C → ¬Between B A C ∧ ¬Between A C B

  -- Group III: Axioms of Congruence (Segments)
  III1_seg_copy : ∀ A B A' : Point, A ≠ B → ∃ B' : Point, SegCong A B A' B'
  III2_seg_trans : ∀ A B C D E F : Point, SegCong A B C D → SegCong C D E F → SegCong A B E F
  III2_seg_refl  : ∀ A B : Point, SegCong A B A B

section Theorems
variable [H : HilbertPlane]

/-- Theorem 1.1: Two distinct lines intersect in at most one point. -/
theorem two_lines_at_most_one_intersection (l₁ l₂ : H.Line) (P Q : H.Point)
    (hne : l₁ ≠ l₂) (hP1 : H.On P l₁) (hP2 : H.On P l₂) (hQ1 : H.On Q l₁) (hQ2 : H.On Q l₂) :
    P = Q := by
  by_contra hPQ
  have heq := H.I2_line_unique P Q l₁ l₂ hPQ hP1 hQ1 hP2 hQ2
  exact hne heq

end Theorems
end MiniMath.HilbertGeometry
"""


LEAN_MINIMATH_CORE = """/-
  MiniMath-Ext: Unverified Modules from minimath (Algebra, Logic, Calculus)
  Ready for Lake build & formal verification.
-/

namespace MiniMath.Core

-- 1. ALGEBRA: Group Axioms, Uniqueness of Identity & Left Cancellation
class SimpleGroup (G : Type) where
  mul : G → G → G
  one : G
  inv : G → G
  mul_assoc : ∀ a b c : G, mul (mul a b) c = mul a (mul b c)
  one_mul : ∀ a : G, mul one a = a
  mul_one : ∀ a : G, mul a one = a
  inv_mul : ∀ a : G, mul (inv a) a = one

theorem left_identity_unique {G : Type} [SimpleGroup G] (e : G)
    (he : ∀ a : G, SimpleGroup.mul e a = a) : e = SimpleGroup.one := by
  have h1 := he SimpleGroup.one
  rw [SimpleGroup.mul_one] at h1
  exact h1

theorem left_cancel {G : Type} [SimpleGroup G] (a b c : G)
    (h : SimpleGroup.mul a b = SimpleGroup.mul a c) : b = c := by
  have h1 : SimpleGroup.mul (SimpleGroup.inv a) (SimpleGroup.mul a b) =
            SimpleGroup.mul (SimpleGroup.inv a) (SimpleGroup.mul a c) := by rw [h]
  rw [← SimpleGroup.mul_assoc, ← SimpleGroup.mul_assoc,
      SimpleGroup.inv_mul, SimpleGroup.one_mul, SimpleGroup.one_mul] at h1
  exact h1

-- 2. LOGIC: Propositional Logic Syntax & Hilbert-style Deduction
inductive PropForm : Type
  | atom : Nat → PropForm
  | bot  : PropForm
  | imp  : PropForm → PropForm → PropForm

def PropForm.neg (p : PropForm) : PropForm := .imp p .bot

inductive Provable : PropForm → Prop
  | axK (p q : PropForm) : Provable (.imp p (.imp q p))
  | axS (p q r : PropForm) : Provable (.imp (.imp p (.imp q r)) (.imp (.imp p q) (.imp p r)))
  | mp {p q : PropForm} : Provable (.imp p q) → Provable p → Provable q

theorem provable_self_imp (p : PropForm) : Provable (.imp p p) := by
  have h1 := Provable.axS p (.imp p p) p
  have h2 := Provable.axK p (.imp p p)
  have h3 := Provable.mp h1 h2
  have h4 := Provable.axK p p
  exact Provable.mp h3 h4

-- 3. CALCULUS: Epsilon-Delta Sequence Convergence
def SeqConverges (a : Nat → Int) (L : Int) : Prop :=
  ∀ eps : Int, eps > 0 → ∃ N : Nat, ∀ n : Nat, n ≥ N → Int.natAbs (a n - L) < Int.toNat eps

theorem const_seq_converges (c : Int) : SeqConverges (fun _ => c) c := by
  intro eps heps
  refine ⟨0, fun n _ => ?_⟩
  simp
  omega

end MiniMath.Core
"""


# ==============================================================================
# PART 3: PROJECT GENERATOR & TEST RUNNER
# ==============================================================================

def export_lean_project(output_dir: str = "minimath_ext_lean") -> None:
    """Scaffold Lean 4 project files for Lambda Calculus, Hilbert Geometry, and MiniMath."""
    os.makedirs(os.path.join(output_dir, "MiniMathExt"), exist_ok=True)

    files = {
        os.path.join(output_dir, "lean-toolchain"): "leanprover/lean4:v4.14.0\n",
        os.path.join(output_dir, "lakefile.lean"): (
            'import Lake\nopen Lake DSL\n\n'
            'package «minimath_ext» where\n\n'
            '@[default_target]\nlean_lib «MiniMathExt» where\n'
        ),
        os.path.join(output_dir, "MiniMathExt", "Lambda.lean"): build_lambda_module(),
        os.path.join(output_dir, "MiniMathExt", "HilbertGeometry.lean"): LEAN_HILBERT_MODULE,
        os.path.join(output_dir, "MiniMathExt", "MiniMathCore.lean"): LEAN_MINIMATH_CORE,
    }

    for path, content in files.items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
    print(f"[OK] Generated Lean 4 project scaffold in ./{output_dir}/")


def verify_lean_files(output_dir: str = "minimath_ext_lean") -> None:
    """Run `lake build` if Lean 4 is installed in the environment."""
    if shutil.which("lake") is None:
        print("[INFO] `lake` not found on PATH. Lean files were exported and are ready for Lean 4.")
        return

    res = subprocess.run(["lake", "build"], cwd=output_dir, capture_output=True, text=True)
    if res.returncode == 0:
        print("[PASS] `lake build` succeeded with 0 errors!")
    else:
        print("[FAIL] `lake build` reported errors:\n", res.stderr or res.stdout)


def run_demo() -> None:
    print("=== 1. Testing Python De Bruijn Lambda Calculus Evaluator ===")
    c2 = church_numeral(2)
    c3 = church_numeral(3)

    expr_add = App(App(CHURCH_ADD, c2), c3)
    res_add = eval_normal(expr_add)
    expected_5 = church_numeral(5)
    assert res_add == expected_5, f"Expected {expected_5}, got {res_add}"
    print(f"Church 2 + 3 = {res_add} (Matches Church 5: True)")

    expr_mul = App(App(CHURCH_MUL, c2), c3)
    res_mul = eval_normal(expr_mul)
    expected_6 = church_numeral(6)
    assert res_mul == expected_6, f"Expected {expected_6}, got {res_mul}"
    print(f"Church 2 * 3 = {res_mul} (Matches Church 6: True)")

    print("\n=== 2. Generating Lean 4 Modules (Lambda, Hilbert Geometry, MiniMath) ===")
    export_lean_project("minimath_ext_lean")
    verify_lean_files("minimath_ext_lean")


if __name__ == "__main__":
    run_demo()