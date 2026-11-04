import Mathlib

/-!
# Geometry behind the fisheye correction

These theorems establish the mathematics of the method. They say nothing about whether
this camera follows the model or whether fitted values are right; that needs measurement.
Spec: `docs/specs/FE-001-fisheye-correction.md`.
-/

namespace FisheyeProofs

open Matrix

/-! ## Perspective: pose does not bend lines -/

/-- A camera pose `X ↦ R (X - c)` sends a 3D line to a 3D line, for any `R` and `c`.
So perspective and fisheye separate: the pose only changes which line the lens sees. -/
theorem pose_maps_line_to_line (R : Matrix (Fin 3) (Fin 3) ℝ) (a d c : Fin 3 → ℝ) (t : ℝ) :
    R *ᵥ ((a + t • d) - c) = R *ᵥ (a - c) + t • (R *ᵥ d) := by
  have : (a + t • d) - c = (a - c) + t • d := by abel
  rw [this, mulVec_add, mulVec_smul]

/-- Every point of a line through `a` with direction `d` lies in the plane through the
camera with normal `a × d`. This is the constraint the line fit measures. -/
theorem line_lies_in_plane_through_camera (a₁ a₂ a₃ d₁ d₂ d₃ t : ℝ) :
    (a₂ * d₃ - a₃ * d₂) * (a₁ + t * d₁) + (a₃ * d₁ - a₁ * d₃) * (a₂ + t * d₂)
      + (a₁ * d₂ - a₂ * d₁) * (a₃ + t * d₃) = 0 := by
  ring

/-! ## Rectilinear output keeps straight lines straight -/

/-- A ray in a plane through the camera lands on one straight line of the rectilinear image. -/
theorem rectilinear_plane_to_line (n₁ n₂ n₃ X Y Z : ℝ) (hZ : Z ≠ 0)
    (h : n₁ * X + n₂ * Y + n₃ * Z = 0) :
    n₁ * (X / Z) + n₂ * (Y / Z) + n₃ = 0 := by
  field_simp
  linarith

/-- Together: any 3D line, seen from any pose, is straight in the rectilinear image,
for the points in front of the camera. -/
theorem rectilinear_line_is_straight (a₁ a₂ a₃ d₁ d₂ d₃ t : ℝ) (hZ : a₃ + t * d₃ ≠ 0) :
    (a₂ * d₃ - a₃ * d₂) * ((a₁ + t * d₁) / (a₃ + t * d₃))
      + (a₃ * d₁ - a₁ * d₃) * ((a₂ + t * d₂) / (a₃ + t * d₃))
      + (a₁ * d₂ - a₂ * d₁) = 0 :=
  rectilinear_plane_to_line _ _ _ _ _ _ hZ (line_lies_in_plane_through_camera a₁ a₂ a₃ d₁ d₂ d₃ t)

/-! ## The lens model can be inverted where it increases -/

/-- OpenCV's fisheye radial model with `k₃ = k₄ = 0`, without the focal factor. -/
def radial (k₁ k₂ θ : ℝ) : ℝ := θ + k₁ * θ ^ 3 + k₂ * θ ^ 5

theorem radial_hasDerivAt (k₁ k₂ θ : ℝ) :
    HasDerivAt (radial k₁ k₂) (1 + k₁ * (3 * θ ^ 2) + k₂ * (5 * θ ^ 4)) θ := by
  have h : HasDerivAt (fun x : ℝ => x + k₁ * x ^ 3 + k₂ * x ^ 5)
      (1 + k₁ * (((3 : ℕ) : ℝ) * θ ^ (3 - 1)) + k₂ * (((5 : ℕ) : ℝ) * θ ^ (5 - 1))) θ :=
    ((hasDerivAt_id' θ).add ((hasDerivAt_pow 3 θ).const_mul k₁)).add
      ((hasDerivAt_pow 5 θ).const_mul k₂)
  change HasDerivAt (fun x : ℝ => x + k₁ * x ^ 3 + k₂ * x ^ 5) _ θ
  convert h using 1

/-- If the model's derivative is positive on `[0, θmax]`, each image radius has one angle. -/
theorem radial_injOn (k₁ k₂ θmax : ℝ)
    (hpos : ∀ θ ∈ Set.Icc 0 θmax, 0 < 1 + k₁ * (3 * θ ^ 2) + k₂ * (5 * θ ^ 4)) :
    Set.InjOn (radial k₁ k₂) (Set.Icc 0 θmax) := by
  have hmono : StrictMonoOn (radial k₁ k₂) (Set.Icc 0 θmax) := by
    apply strictMonoOn_of_deriv_pos (convex_Icc 0 θmax)
    · exact fun θ _ => (radial_hasDerivAt k₁ k₂ θ).continuousAt.continuousWithinAt
    · intro θ hθ
      rw [(radial_hasDerivAt k₁ k₂ θ).deriv]
      exact hpos θ (interior_subset hθ)
  exact hmono.injOn

/-- The ray at polar angle `θ` and azimuth `φ`. -/
noncomputable def ray (θ φ : ℝ) : ℝ × ℝ × ℝ :=
  (Real.sin θ * Real.cos φ, Real.sin θ * Real.sin φ, Real.cos θ)

/-- Back-projection is well defined: pixels at the same azimuth and radius share one ray. -/
theorem backprojection_unique (k₁ k₂ θmax θ θ' φ : ℝ)
    (hpos : ∀ x ∈ Set.Icc 0 θmax, 0 < 1 + k₁ * (3 * x ^ 2) + k₂ * (5 * x ^ 4))
    (hθ : θ ∈ Set.Icc 0 θmax) (hθ' : θ' ∈ Set.Icc 0 θmax)
    (h : radial k₁ k₂ θ' = radial k₁ k₂ θ) :
    ray θ' φ = ray θ φ := by
  rw [radial_injOn k₁ k₂ θmax hpos hθ' hθ h]

/-! ## Pannini output bends straight lines -/

/-- Basic Pannini (`d = 1`) of the horizontal line `Y = 1, Z = 1`, written with
`t = tan (longitude / 2)` so that `sin = 2t/(1+t²)` and `cos = (1-t²)/(1+t²)`.
The image of that straight line is the parabola `(2t, 1 - t²)`. -/
theorem pannini_line_is_parabola (t : ℝ) :
    let s := 2 * t / (1 + t ^ 2)
    let c := (1 - t ^ 2) / (1 + t ^ 2)
    2 * s / (1 + c) = 2 * t ∧ 2 / (1 + c) * c = 1 - t ^ 2 := by
  have h : (1 + t ^ 2) ≠ 0 := by positivity
  constructor <;> (field_simp; ring)

/-- Three points of that image are not collinear, so Pannini is not line preserving. -/
theorem pannini_not_collinear :
    let p := fun t : ℝ => (2 * t, 1 - t ^ 2)
    ((p 1).1 - (p 0).1) * ((p (-1)).2 - (p 0).2)
      - ((p 1).2 - (p 0).2) * ((p (-1)).1 - (p 0).1) ≠ 0 := by
  norm_num

end FisheyeProofs
