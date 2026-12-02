# Opening Part Architecture

## Current scope

Opening Part is selected by `DesignStandardCode`. The d_st 3 Box Type formula
is implemented from `VBA_code/Opening_Part_Box_Type.bas` and connected to the
Pole and `EvaluatedPosition` workflow through
`calculate_with_opening_parts()`.

Confirmed Opening Part identities:

- `BOX`
- `R_TYPE`
- `SMART`
- `TOTSURESU`
- `STRESS_RELIEF`

They are defined by `domain.opening_part.OpeningPartType`.

## Formula implementation locations for d_st 3

Each type has an independent calculator file. These are the locations where
the confirmed formulas will be implemented:

| Opening type | Calculator file | Class |
|---|---|---|
| Box Type | `calculation/opening_part/standard_3/box.py` | `BoxTypeOpeningPartCalculator` |
| R-Type | `calculation/opening_part/standard_3/r_type.py` | `RTypeOpeningPartCalculator` (implemented) |
| Smart Opening | `calculation/opening_part/standard_3/smart.py` | `SmartOpeningPartCalculator` |
| Totsuresu Opening | `calculation/opening_part/standard_3/totsuresu.py` | `TotsuresuOpeningPartCalculator` |
| Stress Relief Opening | `calculation/opening_part/standard_3/stress_relief.py` | `StressReliefOpeningPartCalculator` |

`Standard3OpeningPartPolicy` in `calculation/opening_part/policies.py` only
selects the correct type calculator. Engineering formulas should not be placed
inside that dispatcher.

Example inspection:

```python
from domain.opening_part import OpeningPartType

calculator = standard.opening_part_policy.calculator_for(
    OpeningPartType.BOX
)
```

### d_st 3 Box Type usage

```python
from domain.opening_part import BoxTypeOpeningPart, OpeningPartMomentSource

opening = BoxTypeOpeningPart(
        name="Opening-1",
        evaluation_height_m=0.75,
        box_width_mm=150.0,
        opening_width_mm=130.0,
        box_dehaba_mm=20.0,
        box_thickness_mm=4.5,
        moment_source=OpeningPartMomentSource.LOWEST_EVALUATED_HEIGHT,
)

workflow = Standard34CalculationWorkflow(
    design_standard=standard,
    pole_assembly=pole_assembly,
    direct_objects=direct_objects,
    overhead_wires=overhead_wires,
    arm_assembly=arm_assembly,
    opening_parts=(opening,),
)

result = workflow.calculate_with_opening_parts((6.0, 3.0, 0.0))
```

The implementation preserves the VBA sequence, including:

- VBA constant `pi = 3.141592654`;
- `RInt1`, `RInt2` and `RInt3` decimal rounding boundaries;
- three significant figures for `Zy2` through the VBA `Fkb_SF` rule;
- governing section modulus `min(Zx, Zy1, Zy2)`;
- hard-coded Box Type allowable bending stress `235 N/mm2`;
- bending stress rounded to one decimal;
- safety factor rounded to three decimals.

Confirmed geometry precision rule:

- `c`, `d`, `e`, `f`, `g`, and `h` remain unrounded calculation values;
- any decimal rounding shown for these values is report formatting only;
- report formatting must never feed a rounded geometry value back into the
  calculation engine.

Confirmed manually traceable result rule:

- `Zx`, `Zy1`, and `Zy2` are rounded at their confirmed calculation boundary,
  and those same values are exposed in the report;
- bending stress uses the rounded governing section modulus, not a hidden
  higher-precision section modulus;
- safety factor uses the rounded bending stress;
- moment, section modulus, stress, and safety factor must therefore be
  reproducible with a manual calculator from the reported values;
- this intentionally differs from an Excel sheet that displays rounded values
  while silently carrying hidden precision into the next formula.

The structural workflow derives Pole diameter, lower thickness, material and
allowable at the Opening Part height. `LOWEST_EVALUATED_HEIGHT` uses the moment
from the lowest supplied Pole evaluation height. `ACTUAL_OPENING_HEIGHT` adds
the Opening Part height to the calculated positions and uses its actual d_st 3
combined moment. The current Opening Part check always selects the 90-degree
straight wind result.

### d_st 3 R-Type usage

```python
from domain.opening_part import RTypeOpeningPart, OpeningPartMomentSource

opening = RTypeOpeningPart(
    name="R-Opening-1",
    evaluation_height_m=0.75,
    opening_width_mm=130.0,
    moment_source=OpeningPartMomentSource.LOWEST_EVALUATED_HEIGHT,
)
```

R-Type reuses the same Pole/evaluation workflow, moment-source modes,
allowable material value, 90-degree wind case, safety rule, and engineering
note as Box Type. Its type-specific calculator implements only the R-Type
geometry, moment of inertia, and section modulus formulas supplied in
`VBA_code/Opening_Part_R_Type.bas`.

## Policy selection

Use the policy carried by a `DesignStandard`:

```python
standard = DesignStandardFactory.create(
    3,
    structure_height_m=10.0,
)

opening_policy = standard.opening_part_policy
```

The policy can also be inspected independently:

```python
from calculation.opening_part import opening_part_policy_for

opening_policy = opening_part_policy_for(3)
```

Current mapping:

| d_st | Policy | Status |
|---:|---|---|
| 1 | `UnconfiguredOpeningPartPolicy` | `NOT_CONFIGURED` |
| 2 | `UnconfiguredOpeningPartPolicy` | `NOT_CONFIGURED` |
| 3 | `Standard3OpeningPartPolicy` | `PARTIALLY_IMPLEMENTED` |
| 4 | `UnconfiguredOpeningPartPolicy` | `NOT_CONFIGURED` |
| 5 | `UnconfiguredOpeningPartPolicy` | `NOT_CONFIGURED` |
| 6 | `UnconfiguredOpeningPartPolicy` | `NOT_CONFIGURED` |
| 7 | `UnconfiguredOpeningPartPolicy` | `NOT_CONFIGURED` |
| 8 | `UnconfiguredOpeningPartPolicy` | `NOT_CONFIGURED` |
| 9 | `UnconfiguredOpeningPartPolicy` | `NOT_CONFIGURED` |

`PARTIALLY_IMPLEMENTED` means the d_st 3 Box Type and R-Type methods are
available while Smart, Totsuresu and Stress Relief still await confirmed
formulas.
`NOT_CONFIGURED` means no method has been specified for that design standard.
A policy never falls back to another standard.

## Next implementation step for d_st 3

After the formulas are confirmed, the d_st 3 policy can be extended with:

1. Explicit immutable input DTOs and units for each Opening Part type.
2. Geometry and range validation confirmed by engineering rules.
3. Intermediate and final result DTOs.
4. Rounding at every confirmed calculation boundary.
5. Integration with the relevant Pole and EvaluatedPosition calculation.
6. JSON output mapping outside the calculation domain.
7. Excel/Python parity and regression tests.

No geometry field, section-property reduction, stress formula, allowable,
utilization rule, or effect on other evaluation points should be introduced
before those rules are supplied.
