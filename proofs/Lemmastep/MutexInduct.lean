namespace Lemmastep.MutexInduct

/-- 偶数归纳定义 -/
inductive Even : Nat → Prop where
  | zero : Even 0
  | succ_succ (n : Nat) : Even n → Even (n + 2)

/-- 奇数 -/
inductive Odd : Nat → Prop where
  | one : Odd 1
  | succ_succ (n : Nat) : Odd n → Odd (n + 2)

theorem even_zero : Even 0 := Even.zero

theorem odd_one : Odd 1 := Odd.one

/-- 偶加偶仍偶：对偶数证据 hb 作构造归纳。
    零基例中 a+0 定义上即 a，直接用 ha；
    后继步 b = n+2，而 a+(n+2) 定义上等于 (a+n)+2，用 Even.succ_succ 套归纳假设。 -/
theorem even_add_even_gap {a b : Nat} (ha : Even a) (hb : Even b) : Even (a + b) := by
  induction hb with
  | zero => exact ha
  | succ_succ n hn ih => exact Even.succ_succ (a + n) ih

/-- 缺口：不能既偶又奇（互斥），保留为 P06 演练卡点 E07 -/
theorem even_odd_mutex_gap {n : Nat} (he : Even n) (ho : Odd n) : False := by
  sorry

end Lemmastep.MutexInduct
