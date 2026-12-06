import FormalConjecturesUtil

/-!
# Erdős Problem 23

*References:*
* [erdosproblems.com/23](https://www.erdosproblems.com/23)
* [OEIS A389646](https://oeis.org/A389646)
* [Balogh-Clemen-Lidicky, Max Cuts in Triangle-free Graphs](https://arxiv.org/abs/2103.14179)
* [McKay, Extremal graphs for bipartization of triangle-free graphs](https://users.cecs.anu.edu.au/~bdm/data/graphs.html)
-/

open SimpleGraph BigOperators

namespace Erdos23

/--
The blow-up of the 5-cycle $C_5$: replace each vertex of $C_5$ with an independent set of $n$
vertices, and connect two vertices iff their corresponding vertices in $C_5$ are adjacent.
The vertex set is $\mathbb{Z}/5\mathbb{Z} \times \{0, \ldots, n-1\}$, where $(i, a)$ and $(j, b)$
are adjacent iff $j = i + 1$ or $i = j + 1$ in $\mathbb{Z}/5\mathbb{Z}$.
-/
def blowupC5 (n : ℕ) : SimpleGraph (ZMod 5 × Fin n) :=
  SimpleGraph.fromRel fun (i, _) (j, _) => i + 1 = j ∨ j + 1 = i

section PartialResults

open scoped Classical

variable {V : Type} [Fintype V]

private theorem independent_cut_card (G : SimpleGraph V) (S : Set V) (hind : G.IsIndepSet S) :
    (G.between S Sᶜ).edgeFinset.card =
      ∑ w ∈ S.toFinset, G.degree w := by
  classical
  let H := G.between S Sᶜ
  have hb : H.IsBipartiteWith S.toFinset (S.toFinsetᶜ : Finset V) := by
    simpa [H] using (between_isBipartiteWith (G := G) (s := S) disjoint_compl_right)
  change H.edgeFinset.card = _
  rw [← isBipartiteWith_sum_degrees_eq_card_edges hb]
  apply Finset.sum_congr rfl
  intro w hw
  have hw' : w ∈ S := by simpa using hw
  rw [← card_neighborFinset_eq_degree, ← card_neighborFinset_eq_degree]
  congr 1
  ext x
  simp only [mem_neighborFinset, H, between_adj]
  constructor
  · exact fun h ↦ h.1
  · intro hx
    exact ⟨hx, Or.inl ⟨hw', fun hx' ↦ hind hw' hx' hx.ne hx⟩⟩

private theorem neighbor_cut_card (G : SimpleGraph V) (hG : G.CliqueFree 3) (v : V) :
    (G.between (G.neighborSet v) (G.neighborSet v)ᶜ).edgeFinset.card =
      ∑ w ∈ G.neighborFinset v, G.degree w :=
  independent_cut_card G (G.neighborSet v) (G.isIndepSet_neighborSet_of_triangleFree hG v)

private theorem sum_neighbor_degrees (G : SimpleGraph V) :
    (∑ v, ∑ w ∈ G.neighborFinset v, G.degree w) = ∑ w, G.degree w ^ 2 := by
  classical
  simp_rw [neighborFinset_eq_filter, Finset.sum_filter]
  rw [Finset.sum_comm]
  apply Finset.sum_congr rfl
  intro w _
  simp_rw [G.adj_comm (v := w)]
  rw [← Finset.sum_filter]
  simp [← neighborFinset_eq_filter, sq]

private theorem finish_cut (G H : SimpleGraph V) (n : ℕ) (hle : H ≤ G) (hb : H.IsBipartite)
    (hk : G.edgeFinset.card ≤ H.edgeFinset.card + n^2) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  refine ⟨H, hle, hb, ?_⟩
  rw [Finset.card_sdiff_of_subset (edgeFinset_mono hle)]
  omega

private theorem bound_of_independent_set (n : ℕ) (G : SimpleGraph V) (S : Set V) (hind : G.IsIndepSet S)
    (hv : G.edgeFinset.card ≤ (∑ w ∈ S.toFinset, G.degree w) + n^2) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  classical
  let H := G.between S Sᶜ
  apply finish_cut G H n between_le (between_isBipartite disjoint_compl_right)
  have hc := independent_cut_card G S hind
  apply hv.trans (Nat.add_le_add_right _ _)
  apply Eq.le (hc.symm.trans _)
  exact congrArg (fun i ↦ (@SimpleGraph.edgeFinset V H i).card) (Subsingleton.elim _ _)

private theorem bound_of_neighbor_witness (n : ℕ) (G : SimpleGraph V) (hG : G.CliqueFree 3) (v : V)
    (hv : G.edgeFinset.card ≤ (∑ w ∈ G.neighborFinset v, G.degree w) + n^2) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  classical
  let H := G.between (G.neighborSet v) (G.neighborSet v)ᶜ
  apply finish_cut G H n between_le (between_isBipartite disjoint_compl_right)
  have hc := neighbor_cut_card G hG v
  apply hv.trans (Nat.add_le_add_right _ _)
  apply Eq.le (hc.symm.trans _)
  exact congrArg (fun i ↦ (@SimpleGraph.edgeFinset V H i).card) (Subsingleton.elim _ _)

theorem bound_of_dense (n : ℕ) (hV : Fintype.card V = 5 * n)
    (G : SimpleGraph V) (hG : G.CliqueFree 3) (hm : 5 * n^2 ≤ G.edgeFinset.card) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  classical
  cases isEmpty_or_nonempty V with
  | inl h =>
    letI := h
    refine ⟨G, le_rfl, ⟨SimpleGraph.Coloring.mk (fun x ↦ isEmptyElim x) (fun {x} ↦ isEmptyElim x)⟩, ?_⟩
    calc
      _ = 0 := Finset.card_eq_zero.mpr (Finset.eq_empty_of_forall_notMem (fun e _ ↦ isEmptyElim e))
      _ ≤ _ := Nat.zero_le _
  | inr h =>
    letI := h
    let k (v : V) := ∑ w ∈ G.neighborFinset v, G.degree w
    have hpoint (v : V) : 4 * n * G.degree v ≤ G.degree v ^ 2 + 4 * n^2 := by
      have h' := sq_nonneg ((G.degree v : ℤ) - 2 * (n : ℤ))
      zify
      nlinarith
    have hsum := Finset.sum_le_sum fun v (_ : v ∈ (Finset.univ : Finset V)) ↦ hpoint v
    rw [← Finset.mul_sum, G.sum_degrees_eq_twice_card_edges,
      Finset.sum_add_distrib] at hsum
    simp only [Finset.sum_const, Finset.card_univ, smul_eq_mul, hV] at hsum
    have hall : (∑ _ : V, G.edgeFinset.card) ≤ ∑ v : V, (k v + n^2) := by
      simp only [Finset.sum_const, Finset.card_univ, smul_eq_mul, Finset.sum_add_distrib,
        k, sum_neighbor_degrees, hV]
      nlinarith [Nat.mul_le_mul_left (3*n) hm]
    obtain ⟨v, _, hv⟩ := Finset.exists_le_of_sum_le Finset.univ_nonempty hall
    exact bound_of_neighbor_witness n G hG v hv

private def boolCut (G : SimpleGraph V) (f : V → Bool) : SimpleGraph V :=
  G.between {v | f v = true} {v | f v = true}ᶜ

private theorem boolCut_edges (G : SimpleGraph V) (f : V → Bool) :
    (boolCut G f).edgeFinset = G.edgeFinset.filter (fun e ↦ ¬(e.map f).IsDiag) := by
  classical
  ext e
  obtain ⟨a, b⟩ := e
  simp only [Finset.mem_filter, mem_edgeFinset, mem_edgeSet, boolCut, between_adj,
    Set.mem_setOf_eq, Set.mem_compl_iff, Sym2.map_mk, Prod.map_apply, Sym2.mk_isDiag_iff]
  cases f a <;> cases f b <;> simp

private noncomputable def flipBit (a : V) : Equiv.Perm (V → Bool) :=
  Function.Involutive.toPerm (fun f x ↦ if x = a then !(f x) else f x) (by
    intro f
    funext x
    by_cases h : x = a <;> simp [h])

private theorem count_split (a b : V) (hab : a ≠ b) :
    Fintype.card (V → Bool) = 2 * (∑ f : V → Bool, if f a ≠ f b then 1 else 0) := by
  classical
  let hit (f : V → Bool) : ℕ := if f a ≠ f b then 1 else 0
  have per (f : V → Bool) : hit f + hit (flipBit a f) = 1 := by
    simp only [hit, flipBit, Function.Involutive.coe_toPerm, if_neg hab.symm]
    cases ha : f a <;> cases hb : f b <;> decide
  change _ = 2 * ∑ f, hit f
  calc
    _ = ∑ _ : V → Bool, (1 : ℕ) := by simp
    _ = ∑ f : V → Bool, (hit f + hit (flipBit a f)) := by simp_rw [per]
    _ = _ := by rw [Finset.sum_add_distrib, Equiv.sum_comp (flipBit a) hit, two_mul]

private theorem exists_half_cut (G : SimpleGraph V) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧
      (G.edgeFinset.card = 0 ∨ G.edgeFinset.card < 2 * H.edgeFinset.card) := by
  classical
  let hit (e : Sym2 V) (f : V → Bool) : ℕ := if ¬(e.map f).IsDiag then 1 else 0
  have per (e : Sym2 V) (he : e ∈ G.edgeFinset) :
      Fintype.card (V → Bool) = 2 * ∑ f, hit e f := by
    obtain ⟨a, b⟩ := e
    simpa [hit, Sym2.map_mk, Sym2.mk_isDiag_iff] using
      count_split a b ((mem_edgeFinset.mp he).ne)
  have hall : (∑ _ : V → Bool, G.edgeFinset.card) = ∑ f, 2 * (boolCut G f).edgeFinset.card := by
    calc
      _ = ∑ _ ∈ G.edgeFinset, Fintype.card (V → Bool) := by simp [Nat.mul_comm]
      _ = ∑ e ∈ G.edgeFinset, 2 * ∑ f : V → Bool, hit e f := Finset.sum_congr rfl per
      _ = ∑ f : V → Bool, 2 * ∑ e ∈ G.edgeFinset, hit e f := by
        simp_rw [Finset.mul_sum]
        rw [Finset.sum_comm]
      _ = _ := by simp_rw [boolCut_edges, Finset.card_filter, hit]
  by_cases hz : G.edgeFinset.card = 0
  · exact ⟨boolCut G (fun _ ↦ false), between_le, between_isBipartite disjoint_compl_right, Or.inl hz⟩
  have hex : ∃ f : V → Bool, G.edgeFinset.card < 2 * (boolCut G f).edgeFinset.card := by
    by_contra! h
    have hzero : (boolCut G (fun _ ↦ false)).edgeFinset.card = 0 := by
      rw [boolCut_edges]
      apply Finset.card_eq_zero.mpr
      apply Finset.eq_empty_of_forall_notMem
      rintro ⟨a, b⟩ he
      simp [Sym2.map_mk] at he
    have hs : (∑ f, 2 * (boolCut G f).edgeFinset.card) < ∑ _ : V → Bool, G.edgeFinset.card := by
      refine Finset.sum_lt_sum (fun f _ ↦ h f) ⟨fun _ ↦ false, Finset.mem_univ _, ?_⟩
      simpa [hzero] using Nat.pos_of_ne_zero hz
    exact (Nat.lt_irrefl _ (hs.trans_le hall.le))
  obtain ⟨f, hf⟩ := hex
  exact ⟨boolCut G f, between_le, between_isBipartite disjoint_compl_right, Or.inr hf⟩

theorem bound_of_sparse (n : ℕ) (G : SimpleGraph V) (hm : G.edgeFinset.card ≤ 2 * n^2 + 2) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  classical
  obtain ⟨H, hle, hb, hh⟩ := exists_half_cut G
  refine ⟨H, hle, hb, ?_⟩
  rw [Finset.card_sdiff_of_subset]
  · rcases hh with h | h <;> omega
  · exact edgeFinset_mono hle

private def pentColor (i k : ZMod 5) : Bool := k - i == 2 || k - i == 4

private theorem pent_bad_pair : ∀ i a b : ZMod 5, (a + 1 = b ∨ b + 1 = a) →
    pentColor i a = pentColor i b → (a = i ∧ b = i + 1) ∨ (b = i ∧ a = i + 1) := by
  decide

private theorem small_pent_pair (p : V → ZMod 5) (n : ℕ) (hV : Fintype.card V = 5*n) :
    ∃ i : ZMod 5, (Finset.univ.filter (fun v ↦ p v = i)).card *
      (Finset.univ.filter (fun v ↦ p v = i + 1)).card ≤ n^2 := by
  classical
  let k (i : ZMod 5) := (Finset.univ.filter (fun v ↦ p v = i)).card
  have hsum : (∑ i, k i) = 5*n := by
    simpa [k, hV] using (Finset.sum_card_fiberwise_eq_card_filter Finset.univ Finset.univ p)
  have hsum' : (∑ i, k (i+1)) = ∑ i, k i := Equiv.sum_comp (Equiv.addRight 1) k
  have hsum2 : (∑ i, (k i + k (i+1))) ≤ ∑ _ : ZMod 5, (2*n) := by
    rw [Finset.sum_add_distrib, hsum', hsum]
    simp [ZMod.card]
    omega
  obtain ⟨i, _, hi⟩ := Finset.exists_le_of_sum_le Finset.univ_nonempty hsum2
  refine ⟨i, ?_⟩
  change k i * k (i+1) ≤ n^2
  have hs := Nat.pow_le_pow_left hi 2
  have hs' := sq_nonneg ((k i : ℤ) - (k (i+1) : ℤ))
  zify at hs ⊢
  nlinarith

theorem bound_of_pentagon_map (n : ℕ) (hV : Fintype.card V = 5 * n) (G : SimpleGraph V)
    (p : V → ZMod 5) (hp : ∀ {v w}, G.Adj v w → p v + 1 = p w ∨ p w + 1 = p v) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  classical
  obtain ⟨i, hi⟩ := small_pent_pair p n hV
  let A := Finset.univ.filter (fun v ↦ p v = i)
  let B := Finset.univ.filter (fun v ↦ p v = i+1)
  let f (v : V) := pentColor i (p v)
  let H := boolCut G f
  refine ⟨H, between_le, between_isBipartite disjoint_compl_right, ?_⟩
  apply le_trans _ hi
  change _ ≤ A.card * B.card
  apply (Finset.card_le_card _).trans (Finset.card_image₂_le (fun a b : V ↦ s(a,b)) A B)
  intro e he
  obtain ⟨a, b⟩ := e
  obtain ⟨hab, hn⟩ := Finset.mem_sdiff.mp he
  have hab' : G.Adj a b := mem_edgeFinset.mp hab
  have hcol : f a = f b := by
    by_contra hc
    apply hn
    apply mem_edgeFinset.mpr
    change G.Adj a b ∧ _
    refine ⟨hab', ?_⟩
    change (f a = true ∧ f b ≠ true) ∨ (f a ≠ true ∧ f b = true)
    cases ha : f a <;> cases hb : f b <;> simp_all
  obtain h | h := pent_bad_pair i (p a) (p b) (hp hab') hcol
  · exact Finset.mem_image₂.mpr ⟨a, by simp [A, h.1], b, by simp [B, h.2], rfl⟩
  · exact Finset.mem_image₂.mpr ⟨b, by simp [A, h.1], a, by simp [B, h.2], Sym2.eq_swap⟩

private def consecutive (a b : ZMod 5) : Prop := a+1 = b ∨ b+1 = a

private theorem blowup_projects {n : ℕ} {x y : ZMod 5 × Fin n} (h : (blowupC5 n).Adj x y) :
    consecutive x.1 y.1 := by
  obtain ⟨_, h | h⟩ := h
  · exact h
  · exact h.symm

theorem blowup_triangleFree (n : ℕ) : (blowupC5 n).CliqueFree 3 := by
  intro s hs
  obtain ⟨x, y, z, hxy, hxz, hyz, _⟩ := is3Clique_iff.mp hs
  have h : ∀ a b c : ZMod 5, (a+1 = b ∨ b+1 = a) → (a+1 = c ∨ c+1 = a) →
      (b+1 = c ∨ c+1 = b) → False := by decide
  exact h x.1 y.1 z.1 (blowup_projects hxy) (blowup_projects hxz) (blowup_projects hyz)

private def pentVertex {n : ℕ} (q : Fin n × Fin n) (i : ZMod 5) : ZMod 5 × Fin n :=
  (i, ![q.1, q.2, q.1, q.2, q.1 + q.2] i)

private def pentEdge {n : ℕ} (q : Fin n × Fin n) (i : ZMod 5) : Sym2 (ZMod 5 × Fin n) :=
  s(pentVertex q i, pentVertex q (i+1))

private theorem pentEdge_mem {n : ℕ} (q : Fin n × Fin n) (i : ZMod 5) :
    pentEdge q i ∈ (blowupC5 n).edgeFinset := by
  apply mem_edgeFinset.mpr
  have h : ∀ i : ZMod 5, i ≠ i+1 := by decide
  exact ⟨fun e ↦ h i (congrArg Prod.fst e), Or.inl (Or.inl rfl)⟩

private theorem pentVertex_key {n : ℕ} [NeZero n] (q r : Fin n × Fin n) (i : ZMod 5)
    (ha : (pentVertex q i).2 = (pentVertex r i).2)
    (hb : (pentVertex q (i+1)).2 = (pentVertex r (i+1)).2) : q = r := by
  fin_cases i
  · exact Prod.ext ha hb
  · exact Prod.ext hb ha
  · exact Prod.ext ha hb
  · change q.2 = r.2 at ha
    change q.1 + q.2 = r.1 + r.2 at hb
    rw [ha] at hb
    exact Prod.ext (add_right_cancel hb) ha
  · change q.1 + q.2 = r.1 + r.2 at ha
    change q.1 = r.1 at hb
    rw [hb] at ha
    exact Prod.ext hb (add_left_cancel ha)

private theorem pentEdge_key {n : ℕ} [NeZero n] {q r : Fin n × Fin n} {i j : ZMod 5}
    (h : pentEdge q i = pentEdge r j) : q = r := by
  obtain h | h := Sym2.mk_eq_mk_iff.mp h
  · have hi : i = j := congrArg (fun e : (ZMod 5 × Fin n) × (ZMod 5 × Fin n) ↦ e.1.1) h
    subst j
    apply pentVertex_key q r i
    · exact congrArg (fun e : (ZMod 5 × Fin n) × (ZMod 5 × Fin n) ↦ e.1.2) h
    · exact congrArg (fun e : (ZMod 5 × Fin n) × (ZMod 5 × Fin n) ↦ e.2.2) h
  · have hi : i = j+1 := congrArg (fun e : (ZMod 5 × Fin n) × (ZMod 5 × Fin n) ↦ e.1.1) h
    have hj : i+1 = j := congrArg (fun e : (ZMod 5 × Fin n) × (ZMod 5 × Fin n) ↦ e.2.1) h
    have hf : ∀ i j : ZMod 5, i = j+1 → i+1 = j → False := by decide
    exact (hf i j hi hj).elim

/-- Every bipartite graph omits at least one edge of each of `n²` edge-disjoint pentagons. -/
theorem blowup_lower_bound (n : ℕ) (H : SimpleGraph (ZMod 5 × Fin n)) (hb : H.IsBipartite) :
    n^2 ≤ ((blowupC5 n).edgeFinset \ H.edgeFinset).card := by
  classical
  by_cases hn : n = 0
  · subst n
    simp
  letI : NeZero n := ⟨hn⟩
  obtain ⟨c⟩ := hb
  have hodd : ∀ (f : ZMod 5 → Fin 2), ∃ i, f i = f (i+1) := by decide
  choose bad hbad using fun q : Fin n × Fin n ↦ hodd (fun i ↦ c (pentVertex q i))
  let D := (blowupC5 n).edgeFinset \ H.edgeFinset
  have hmem (q : Fin n × Fin n) : pentEdge q (bad q) ∈ D := by
    refine Finset.mem_sdiff.mpr ⟨pentEdge_mem q _, fun he ↦ ?_⟩
    exact c.valid (mem_edgeFinset.mp he) (hbad q)
  let g (q : Fin n × Fin n) : D := ⟨pentEdge q (bad q), hmem q⟩
  have hg : Function.Injective g := fun _ _ h ↦ pentEdge_key (congrArg Subtype.val h)
  have hcard : n^2 ≤ D.card := by
    simpa only [Fintype.card_prod, Fintype.card_fin, Fintype.card_coe, sq] using Fintype.card_le_of_injective g hg
  exact hcard

/-- The conjectured budget is attained exactly on the supplied balanced blow-up. -/
theorem blowup_optimum (n : ℕ) :
    ∃ H : SimpleGraph (ZMod 5 × Fin n), H ≤ blowupC5 n ∧ H.IsBipartite ∧
      ((blowupC5 n).edgeFinset \ H.edgeFinset).card = n^2 := by
  have hv : Fintype.card (ZMod 5 × Fin n) = 5*n := by simp [ZMod.card]
  obtain ⟨H, hle, hb, hh⟩ := bound_of_pentagon_map n hv (blowupC5 n) Prod.fst (fun h ↦ blowup_projects h)
  refine ⟨H, hle, hb, (le_antisymm ?_ (blowup_lower_bound n H hb))⟩
  convert hh using 1
  congr
  exact Subsingleton.elim _ _

private theorem mantel_bound {W : Type} [Fintype W] (K : SimpleGraph W) (hK : K.CliqueFree 3) :
    4 * K.edgeFinset.card ≤ (Fintype.card W)^2 := by
  have hm := hK.card_edgeFinset_le (r := 2)
  have hz : ((Fintype.card W) % 2).choose 2 = 0 := Nat.choose_eq_zero_of_lt (Nat.mod_lt _ (by decide))
  simp [hz] at hm
  omega

private theorem edge_card_instances {W : Type} (G : SimpleGraph W) (i j : Fintype G.edgeSet) :
    (@SimpleGraph.edgeFinset W G i).card = (@SimpleGraph.edgeFinset W G j).card :=
  congrArg (fun l ↦ (@SimpleGraph.edgeFinset W G l).card) (Subsingleton.elim i j)

theorem bound_of_high_degree (n : ℕ) (hV : Fintype.card V = 5*n) (G : SimpleGraph V)
    (htri : G.CliqueFree 3) (v : V) (hv : 3*n ≤ G.degree v + 1) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  classical
  let H := G.between (G.neighborSet v) (G.neighborSet v)ᶜ
  let K := G \ H
  let S : Finset V := (insert v (G.neighborFinset v))ᶜ
  have hind := G.isIndepSet_neighborSet_of_triangleFree htri v
  have hsupport : K.support ⊆ (S : Set V) := by
    rintro x ⟨y, hxy⟩
    have hx : G.Adj x y := hxy.1
    have hn : ¬H.Adj x y := hxy.2
    simp only [S, Finset.mem_coe, Finset.mem_compl, Finset.mem_insert, mem_neighborFinset, not_or]
    constructor
    · rintro rfl
      exact hn ⟨hx, Or.inr ⟨G.loopless _, hx⟩⟩
    · intro hxv
      exact hn ⟨hx, Or.inl ⟨hxv, fun hyv ↦ hind hxv hyv hx.ne hx⟩⟩
  have hcS : Fintype.card (S : Set V) ≤ 2*n := by
    change Fintype.card S ≤ 2*n
    rw [Fintype.card_coe]
    change (insert v (G.neighborFinset v))ᶜ.card ≤ 2*n
    rw [Finset.card_compl, Finset.card_insert_of_notMem (by simp), card_neighborFinset_eq_degree, hV]
    omega
  have hleKG : K ≤ G := sdiff_le
  have hK : (K.induce (S : Set V)).CliqueFree 3 :=
    CliqueFree.comap (Embedding.induce (G := K) (S : Set V)) (CliqueFree.anti hleKG htri)
  have hbound := mantel_bound _ hK
  have hpow := Nat.pow_le_pow_left hcS 2
  have hi : (K.induce (S : Set V)).edgeFinset.card = K.edgeFinset.card := by
    exact (edge_card_instances _ _ _).trans ((card_edgeFinset_induce_of_support_subset hsupport).trans
      (edge_card_instances _ _ _))
  have hb' : 4 * (K.induce (S : Set V)).edgeFinset.card ≤ Fintype.card (S : Set V)^2 :=
    (congrArg (4 * ·) (edge_card_instances _ _ _)).le.trans hbound
  rw [hi] at hb'
  have hcard : K.edgeFinset.card ≤ n^2 := by
    nlinarith only [hb', hpow]
  refine ⟨H, between_le, between_isBipartite disjoint_compl_right, ?_⟩
  refine le_trans (Eq.le ?_) hcard
  congr 1
  ext e
  obtain ⟨a, b⟩ := e
  simp only [Finset.mem_sdiff, mem_edgeFinset, mem_edgeSet]
  rfl

private theorem descend_cut (G K : SimpleGraph V) (hGK : G ≤ K) (n : ℕ)
    (hK : ∃ H : SimpleGraph V, H ≤ K ∧ H.IsBipartite ∧ (K.edgeFinset \ H.edgeFinset).card ≤ n^2) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  classical
  obtain ⟨H, _, hb, hh⟩ := hK
  refine ⟨G ⊓ H, inf_le_left, Colorable.mono_left inf_le_right hb, le_trans (Finset.card_le_card ?_) hh⟩
  rintro ⟨a, b⟩ he
  simp only [Finset.mem_sdiff, mem_edgeFinset, mem_edgeSet] at he ⊢
  exact ⟨hGK he.1, fun h ↦ he.2 ⟨he.1, h⟩⟩

private theorem sum_two_coords (a b : V) (hab : a ≠ b) (L : ZMod 8 → ZMod 8 → ℕ) :
    64 * (∑ f : V → ZMod 8, L (f a) (f b)) = Fintype.card (V → ZMod 8) * (∑ i, ∑ j, L i j) := by
  classical
  have shift (i j : ZMod 8) : (∑ f : V → ZMod 8, L (f a) (f b)) =
      ∑ f : V → ZMod 8, L (f a+i) (f b+j) := by
    let d (v : V) : ZMod 8 := if v = a then i else if v = b then j else 0
    simpa [d, hab.symm] using (Equiv.sum_comp (Equiv.addRight d) (fun f ↦ L (f a) (f b))).symm
  have local_sum (f : V → ZMod 8) : (∑ i : ZMod 8, ∑ j : ZMod 8, L (f a+i) (f b+j)) = ∑ i, ∑ j, L i j := by
    calc
      _ = ∑ i : ZMod 8, ∑ j : ZMod 8, L (f a+i) j := by
        apply Finset.sum_congr rfl
        intro i _
        exact Equiv.sum_comp (Equiv.addLeft (f b)) (L (f a+i))
      _ = _ := Equiv.sum_comp (Equiv.addLeft (f a)) (fun i ↦ ∑ j, L i j)
  calc
    _ = ∑ _ : ZMod 8, ∑ _ : ZMod 8, ∑ f : V → ZMod 8, L (f a) (f b) := by simp [ZMod.card]; ring
    _ = ∑ i : ZMod 8, ∑ j : ZMod 8, ∑ f : V → ZMod 8, L (f a+i) (f b+j) := by
      apply Finset.sum_congr rfl
      intro i _
      exact Finset.sum_congr rfl (fun j _ ↦ shift i j)
    _ = ∑ i : ZMod 8, ∑ f : V → ZMod 8, ∑ j : ZMod 8, L (f a+i) (f b+j) := by
      apply Finset.sum_congr rfl
      exact fun _ _ ↦ Finset.sum_comm
    _ = ∑ f : V → ZMod 8, ∑ i : ZMod 8, ∑ j : ZMod 8, L (f a+i) (f b+j) := Finset.sum_comm
    _ = _ := by simp_rw [local_sum]; simp

private def marker (wide inSet : Bool) (i : ZMod 8) : Bool :=
  !inSet && !(i == 0) && (wide || (!(i == 1) && !(i == 2)))

private theorem marker_count : ∀ wide s t : Bool,
    (∑ i : ZMod 8, ∑ j : ZMod 8, if marker wide s i = marker wide t j then 1 else 0) =
      if s && t then (64 : ℕ) else if s || t then (if wide then 8 else 24) else (if wide then 50 else 34) := by decide

private theorem deleted_boolCut_card (G : SimpleGraph V) (f : V → Bool) :
    (G.edgeFinset \ (boolCut G f).edgeFinset).card =
      ∑ e ∈ G.edgeFinset, if (e.map f).IsDiag then 1 else 0 := by
  classical
  rw [← Finset.card_filter]
  congr 1
  ext e
  simp [boolCut_edges]
  exact Or.inl

private theorem random_independent_cut (G : SimpleGraph V) (S : Set V) (hind : G.IsIndepSet S) (wide : Bool) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧
    64 * (G.edgeFinset \ H.edgeFinset).card + (if wide then 42 else 10) * (∑ w ∈ S.toFinset, G.degree w) ≤
      (if wide then 50 else 34) * G.edgeFinset.card := by
  classical
  let bonus : ℕ := if wide then 42 else 10
  let coeff : ℕ := if wide then 50 else 34
  let K := G.between S Sᶜ
  let c (f : V → ZMod 8) (x : V) := marker wide (decide (x ∈ S)) (f x)
  let bad (e : Sym2 V) (f : V → ZMod 8) : ℕ := if (e.map (c f)).IsDiag then 1 else 0
  let good (e : Sym2 V) : ℕ := if e ∈ K.edgeFinset then 1 else 0
  have hp (e : Sym2 V) (he : e ∈ G.edgeFinset) :
      (∑ f : V → ZMod 8, (64*bad e f + bonus*good e)) = ∑ _ : V → ZMod 8, coeff := by
    obtain ⟨a, b⟩ := e
    have hadj : G.Adj a b := mem_edgeFinset.mp he
    have h := sum_two_coords a b hadj.ne
      (fun i j ↦ if marker wide (decide (a ∈ S)) i = marker wide (decide (b ∈ S)) j then 1 else 0)
    rw [marker_count] at h
    simp only [Finset.sum_add_distrib, ← Finset.mul_sum, Finset.sum_const, Finset.card_univ, smul_eq_mul]
    simp only [bad, c, Sym2.map_mk, Prod.map_apply, Sym2.mk_isDiag_iff]
    rw [h]
    by_cases ha : a ∈ S <;> by_cases hb : b ∈ S
    · exact (hind ha hb hadj.ne hadj).elim
    all_goals cases wide <;> simp [good, K, between_adj, ha, hb, hadj, coeff, bonus] <;> ring
  have hk : K.edgeFinset.card = ∑ e ∈ G.edgeFinset, good e := by
    change _ = ∑ e ∈ G.edgeFinset, if e ∈ K.edgeFinset then 1 else 0
    rw [← Finset.card_filter]
    congr 1
    ext e
    simp only [Finset.mem_filter]
    exact ⟨fun h ↦ ⟨edgeFinset_mono (show K ≤ G from between_le) h, h⟩, And.right⟩
  have hall : (∑ f : V → ZMod 8, (64 * (∑ e ∈ G.edgeFinset, bad e f) + bonus * K.edgeFinset.card)) =
      ∑ _ : V → ZMod 8, coeff * G.edgeFinset.card := by
    calc
      _ = ∑ f : V → ZMod 8, ∑ e ∈ G.edgeFinset, (64*bad e f + bonus*good e) := by
        simp_rw [hk, Finset.mul_sum, Finset.sum_add_distrib]
      _ = ∑ e ∈ G.edgeFinset, ∑ f : V → ZMod 8, (64*bad e f + bonus*good e) := Finset.sum_comm
      _ = ∑ e ∈ G.edgeFinset, ∑ _ : V → ZMod 8, coeff := Finset.sum_congr rfl hp
      _ = _ := by simp; ring
  obtain ⟨f, _, hf⟩ := Finset.exists_le_of_sum_le Finset.univ_nonempty hall.le
  have hcard := deleted_boolCut_card G (c f)
  have hK : K.edgeFinset.card = ∑ w ∈ S.toFinset, G.degree w := independent_cut_card G S hind
  rw [hK] at hf
  refine ⟨boolCut G (c f), between_le, between_isBipartite disjoint_compl_right, le_trans ?_ hf⟩
  apply Nat.add_le_add_right
  apply Nat.mul_le_mul_left
  apply Eq.le
  refine Eq.trans ?_ hcard
  apply congrArg Finset.card
  ext e
  simp only [Finset.mem_sdiff, mem_edgeFinset]

private theorem random_neighborhood_cut (G : SimpleGraph V) (htri : G.CliqueFree 3) (v : V) (wide : Bool) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧
    64 * (G.edgeFinset \ H.edgeFinset).card + (if wide then 42 else 10) * (∑ w ∈ G.neighborFinset v, G.degree w) ≤
      (if wide then 50 else 34) * G.edgeFinset.card :=
  random_independent_cut G (G.neighborSet v) (G.isIndepSet_neighborSet_of_triangleFree htri v) wide

private theorem biased_neighborhood_cut (G : SimpleGraph V) (htri : G.CliqueFree 3) (v : V) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ 64*(G.edgeFinset \ H.edgeFinset).card +
      42*(∑ w ∈ G.neighborFinset v, G.degree w) ≤ 50*G.edgeFinset.card :=
  random_neighborhood_cut G htri v true

/-- A uniform upper bound from a biased random coloring outside one independent neighborhood. -/
theorem bipartization_upper (G : SimpleGraph V) (htri : G.CliqueFree 3) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧
      10752 * (G.edgeFinset \ H.edgeFinset).card ≤ 625 * (Fintype.card V)^2 := by
  classical
  cases isEmpty_or_nonempty V with
  | inl he =>
    letI := he
    refine ⟨G, le_rfl, ⟨SimpleGraph.Coloring.mk (fun x ↦ isEmptyElim x) (fun {x} ↦ isEmptyElim x)⟩, ?_⟩
    have hz (D : Finset (Sym2 V)) : D.card = 0 :=
      Finset.card_eq_zero.mpr (Finset.eq_empty_of_forall_notMem (fun e _ ↦ isEmptyElim e))
    simp [hz]
  | inr he =>
    letI := he
    let N := Fintype.card V
    let k (v : V) := ∑ w ∈ G.neighborFinset v, G.degree w
    have hpoint (v : V) : 4200*N*G.degree v ≤ 7056*G.degree v^2 + 625*N^2 := by
      zify
      nlinarith only [sq_nonneg (84*(G.degree v : ℤ) - 25*(N : ℤ))]
    have hsum := Finset.sum_le_sum (fun v (_ : v ∈ (Finset.univ : Finset V)) ↦ hpoint v)
    rw [← Finset.mul_sum, G.sum_degrees_eq_twice_card_edges, Finset.sum_add_distrib, ← Finset.mul_sum] at hsum
    simp only [Finset.sum_const, Finset.card_univ, smul_eq_mul, ← show Fintype.card V = N from rfl] at hsum
    have hall : (∑ _ : V, 8400*G.edgeFinset.card) ≤ ∑ v : V, (7056*k v + 625*N^2) := by
      simp only [Finset.sum_add_distrib, ← Finset.mul_sum, Finset.sum_const, Finset.card_univ,
        smul_eq_mul, k, sum_neighbor_degrees, N]
      nlinarith only [hsum]
    obtain ⟨v, _, hv⟩ := Finset.exists_le_of_sum_le Finset.univ_nonempty hall
    obtain ⟨H, hle, hb, hc⟩ := biased_neighborhood_cut G htri v
    refine ⟨H, hle, hb, ?_⟩
    dsimp [k, N] at hv
    nlinarith only [hc, hv]

/-- The exact budget holds whenever the edge count is at most `(5*n)²/12`. -/
theorem bound_of_twelfth (n : ℕ) (hV : Fintype.card V = 5*n) (G : SimpleGraph V) (htri : G.CliqueFree 3)
    (hm : 12*G.edgeFinset.card ≤ 25*n^2) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  classical
  cases isEmpty_or_nonempty V with
  | inl he =>
    letI := he
    have hcard : G.edgeFinset.card = 0 :=
      Finset.card_eq_zero.mpr (Finset.eq_empty_of_forall_notMem (fun e _ ↦ isEmptyElim e))
    apply bound_of_sparse n G
    omega
  | inr he =>
    letI := he
    let k (v : V) := ∑ w ∈ G.neighborFinset v, G.degree w
    have hpoint (v : V) : 60*n*G.degree v ≤ 36*G.degree v^2 + 25*n^2 := by
      zify
      nlinarith only [sq_nonneg (6*(G.degree v : ℤ) - 5*(n : ℤ))]
    have hsum := Finset.sum_le_sum (fun v (_ : v ∈ (Finset.univ : Finset V)) ↦ hpoint v)
    rw [← Finset.mul_sum, G.sum_degrees_eq_twice_card_edges, Finset.sum_add_distrib, ← Finset.mul_sum] at hsum
    simp only [Finset.sum_const, Finset.card_univ, smul_eq_mul, hV] at hsum
    have hall : (∑ _ : V, 24*G.edgeFinset.card) ≤ ∑ v : V, (36*k v + 25*n^2) := by
      simp only [Finset.sum_add_distrib, ← Finset.mul_sum, Finset.sum_const, Finset.card_univ,
        smul_eq_mul, hV, k, sum_neighbor_degrees]
      nlinarith only [hsum]
    obtain ⟨v, _, hv⟩ := Finset.exists_le_of_sum_le Finset.univ_nonempty hall
    obtain ⟨H, hle, hb, hc⟩ := random_neighborhood_cut G htri v false
    norm_num at hc
    refine ⟨H, hle, hb, ?_⟩
    dsimp [k] at hv
    omega

/-- It suffices to settle the remaining edge-maximal triangle-free graphs in the middle range. -/
theorem reduce_to_middle (n : ℕ) (hV : Fintype.card V = 5*n) (G : SimpleGraph V) (hG : G.CliqueFree 3)
    (hrest : ∀ K : SimpleGraph V, Maximal (fun J : SimpleGraph V ↦ J.CliqueFree 3) K →
      2*n^2+2 < K.edgeFinset.card → 25*n^2 < 12*K.edgeFinset.card → K.edgeFinset.card < 5*n^2 →
      (∀ v, K.degree v + 1 < 3*n) →
      (¬∃ p : V → ZMod 5, ∀ ⦃v w⦄, K.Adj v w → p v+1 = p w ∨ p w+1 = p v) →
      (∀ S : Set V, K.IsIndepSet S → (∑ w ∈ S.toFinset, K.degree w) + n^2 < K.edgeFinset.card) →
      (∀ (S : Set V) (wide : Bool), K.IsIndepSet S →
        64*(n^2+1) + (if wide then 42 else 10)*(∑ w ∈ S.toFinset, K.degree w) ≤ (if wide then 50 else 34)*K.edgeFinset.card) →
        ∃ H : SimpleGraph V, H ≤ K ∧ H.IsBipartite ∧ (K.edgeFinset \ H.edgeFinset).card ≤ n^2) :
    ∃ H : SimpleGraph V, H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  classical
  obtain ⟨K, hGK, hK⟩ := @Finite.exists_le_maximal _ _ _ (fun J : SimpleGraph V ↦ J.CliqueFree 3) G hG
  apply descend_cut G K hGK n
  by_cases hs : K.edgeFinset.card ≤ 2*n^2+2
  · exact bound_of_sparse n K hs
  by_cases ht : 12*K.edgeFinset.card ≤ 25*n^2
  · exact bound_of_twelfth n hV K hK.1 ht
  by_cases hd : 5*n^2 ≤ K.edgeFinset.card
  · exact bound_of_dense n hV K hK.1 hd
  by_cases hdeg : ∃ v : V, 3*n ≤ K.degree v + 1
  · obtain ⟨v, hv⟩ := hdeg
    exact bound_of_high_degree n hV K hK.1 v hv
  by_cases hp : ∃ p : V → ZMod 5, ∀ ⦃v w⦄, K.Adj v w → p v+1 = p w ∨ p w+1 = p v
  · obtain ⟨p, hp⟩ := hp
    exact bound_of_pentagon_map n hV K p (fun h ↦ hp h)
  by_cases hc : ∃ S : Set V, K.IsIndepSet S ∧ K.edgeFinset.card ≤ (∑ w ∈ S.toFinset, K.degree w) + n^2
  · obtain ⟨S, hind, hs⟩ := hc
    exact bound_of_independent_set n K S hind hs
  by_cases hr : ∃ (S : Set V) (wide : Bool), K.IsIndepSet S ∧ (if wide then 50 else 34)*K.edgeFinset.card <
      64*(n^2+1) + (if wide then 42 else 10)*(∑ w ∈ S.toFinset, K.degree w)
  · obtain ⟨S, wide, hind, hv⟩ := hr
    obtain ⟨H, hle, hb, hh⟩ := random_independent_cut K S hind wide
    exact ⟨H, hle, hb, by omega⟩
  push_neg at hdeg hc hr
  exact hrest K hK (Nat.lt_of_not_ge hs) (Nat.lt_of_not_ge ht) (Nat.lt_of_not_ge hd) hdeg hp hc hr

end PartialResults

open scoped Classical in
/--
Can every triangle-free graph on $5n$ vertices be made bipartite by deleting at most $n^2$ edges?
-/
theorem erdos_23 : 
    ∀ (n : ℕ) (V : Type) [Fintype V], Fintype.card V = 5 * n →
      ∀ (G : SimpleGraph V), G.CliqueFree 3 →
        ∃ (H : SimpleGraph V),
          H ≤ G ∧ H.IsBipartite ∧ (G.edgeFinset \ H.edgeFinset).card ≤ n^2 := by
  intro n V _ hV G hG
  apply reduce_to_middle n hV G hG
  intro K hmax hlo htwelfth hhi hdeg hmap hcut hbias
  -- The remaining maximal triangle-free graph evades the independent-set cut bounds.
  sorry

-- TODO: add the remaining variants/statements/comments

end Erdos23

theorem Erdos23.erdos_23.disproof : ¬ (type_of% @Erdos23.erdos_23) := sorry

#print axioms Erdos23.bound_of_sparse
#print axioms Erdos23.bound_of_twelfth
#print axioms Erdos23.bound_of_dense
#print axioms Erdos23.bound_of_high_degree
#print axioms Erdos23.bound_of_pentagon_map
#print axioms Erdos23.bipartization_upper
#print axioms Erdos23.blowup_triangleFree
#print axioms Erdos23.blowup_lower_bound
#print axioms Erdos23.blowup_optimum
#print axioms Erdos23.reduce_to_middle
#print axioms Erdos23.erdos_23
#print axioms Erdos23.erdos_23.disproof
