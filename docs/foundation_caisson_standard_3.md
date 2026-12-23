# Foundation Caisson d_st = 3

This module calculates Round and Square Caisson foundations for design
standard 3. The formulas follow `VBA_code/_Caisson_fondation/Module_Caisson.bas`
with the engineering decisions confirmed for the Python engine.

## Implementation status

Round and Square Foundation Caisson calculations for d_st 3 are implemented
and engineering-validated against the supplied Excel calculations. The
Python Brent-Dekker beta solution matches Excel Goal Seek more closely than
the former VBA fixed-step `Do While` search.

Rectangular Caisson and d_st 7 New JIL Caisson calculations are outside the
current implemented scope.

## Public units

- horizontal load: N;
- combined moment: N·m;
- plan dimensions and depth: mm;
- soil and foundation unit weight: kN/m³;
- `E0`: N/cm²;
- `KHo`, `KH`, `KVo`, and `KV`: N/cm³;
- `BH` and `BV`: cm.

The calculator keeps horizontal load in N. Combined moment enters the
Foundation component in N·m and is converted locally to N·cm because the
report's K-equations use centimetres. Unlike the old VBA implementation, the
Python calculation does not convert these structural loads to kN and kN·m.
Result objects retain the units used by the report.

## Input-size calculation

```python
from calculation.foundation_caisson import (
    FoundationCaissonInput,
    FoundationCaissonType,
)

foundation_input = FoundationCaissonInput(
    name="Foundation-1",
    caisson_type=FoundationCaissonType.ROUND,
    horizontal_load_n=4854.7,
    combined_moment_nm=23861.7,
    width_a_mm=1000,
    width_b_mm=1000,
    depth_mm=2100,
    soil_n_value=10,
    soil_unit_weight_kn_m3=17,
    foundation_unit_weight_kn_m3=23,
    ground_reaction_coefficient_factor=2,
)

result = design_standard.foundation_caisson_policy.calculate(foundation_input)
```

The result contains the selected triangular or trapezoidal method, all report
coefficients, K1–K3, rotation, demand, capacity, safety factor, status, and beta
solver trace.

## Integrated structural workflow

Use `FoundationCaisson` when loads must come from the Pole calculation:

```python
from domain.foundation_caisson import FoundationCaisson, FoundationCaissonType

foundation = FoundationCaisson(
    name="Foundation-1",
    caisson_type=FoundationCaissonType.ROUND,
    width_a_mm=1000,
    width_b_mm=1000,
    depth_mm=2100,
)

workflow = Standard34CalculationWorkflow(
    design_standard=standard,
    pole_assembly=poles,
    foundation_caissons=(foundation,),
)
bundle = workflow.calculate_with_foundation_caissons((0.0,))
```

The workflow takes `Pf_max` from the resultant horizontal load at the lowest
requested EvaluatedPosition. It takes `Mf_max` from the largest combined moment
at the same position.

## Confirmed engineering rules

- Round uses only Round equations; Square uses only Square equations.
- For the currently supported Square type, `A2 == B2`.
- Depth divided by the shortest plan side must be at least `1/2`:
  `depth_mm / shortest_plan_size_mm >= 0.5`.
- Depth must not exceed 5.8 times the plan size.
- Input size is OK only when safety factor `< 1.0`.
- Recommended size targets safety factor `< 0.9`.
- Recommendation increases depth by 100 mm. If the depth limit is reached, it
  increases the Round diameter or Square side by 100 mm and restarts depth.
- `KH`, `KHo`, `BH`, `KVo`, `KV`, and `BV` are rounded to one decimal in their
  report units. Those rounded values are used in all following formulas.
- Other calculated values currently retain full precision.

## Beta solver

The Python calculation does not reproduce the VBA `beta -= 0.1°` loop. It:

1. scans the valid beta interval for sign-changing brackets;
2. selects the bracket closest to the Excel 80° initial assumption;
3. solves the equation with the bracketed Brent-Dekker method;
4. stores beta, residual, relative error, iteration count, and convergence;
5. explicitly selects the trapezoidal method when no valid root exists.

The d_st=7 Caisson classes remain skeletons. No d_st=3 rounding or formula is
silently reused for New JIL.

## Numbered report mapping

The d_st=3 output mapper selects the numbered block from the calculated
method. Shared page-one and coefficient slots are `1` through `22`.

- triangular method: slots `23` through `38` contain beta-equation values,
  K1-K3, theta, beta accuracy, demand, capacity, and the engineering note;
- trapezoidal method: slots `23` through `29` contain K1-K3, theta, demand,
  capacity, and the engineering note.

Shared slots `1` through `22` contain:

| Slots | Output group |
|---:|---|
| 1-5 | Plan dimensions, horizontal load, combined moment, depth |
| 6-14 | N-value, unit weights, Kp, friction angles, and alpha |
| 15-22 | `KH`, `KHo`, `E0`, `BH`, `KV`, `KVo`, repeated `E0`, and `BV` |

Triangular-only slots `23` through `38` contain the foundation-weight side of
the beta equation, beta in degrees/radians, shape values, K1-K3, rotation,
beta-equation comparison, solver accuracy, solver status, stability demand,
stability capacity, and the engineering note.

Trapezoidal-only slots `23` through `29` contain K1-K3, rotation, stability
demand, stability capacity, and the engineering note.

Round and Square use the same numbered field meanings, but they must not use
the same static drawing/formula template. The output therefore includes one of
these explicit report profiles:

- `ROUND_TRIANGULAR`;
- `ROUND_TRAPEZOIDAL`;
- `SQUARE_TRIANGULAR`;
- `SQUARE_TRAPEZOIDAL`.

Run the supplied manual input from the `python_calc` directory:

```powershell
python manual_check.py --d-st 3 --output foundation-caisson
```

The supplied `1000 x 1000 x 1500 mm` input satisfies the Caisson eligibility
rule because `1500 / 1000 >= 1/2`. The manual output contains both the direct
input calculation and a separately labelled size recommendation.

The `input_size_check` block always reports the applicable rule, actual ratio,
and inclusive minimum depth. For the supplied example it is:

```json
{
  "status": "CALCULATED",
  "required_depth_rule": "depth_mm / shortest_plan_size_mm >= 1 / 2",
  "actual_depth_to_short_side_ratio": 1.5,
  "minimum_inclusive_depth_mm": 500.0
}
```

Input safety requires a factor below `1.0`. The separate recommendation search
starts at the first 100 mm depth increment satisfying the size rule and targets
a safety factor below `0.9`.
