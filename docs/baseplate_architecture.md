# Baseplate Calculation Architecture

Baseplate calculation is selected by `DesignStandard`. Formulas must not be
shared across standards unless an engineering rule explicitly confirms that
they are identical.

## Current readiness

- `d_st = 3`: four formulas are implemented: Square 4-rib/4-bolt, Square
  8-rib/4-bolt, Square 8-rib/8-bolt, and Round 4-rib/4-bolt.
- `d_st = 3`: Tafubase, Strongbase, and N Base remain formula skeletons.
- `d_st = 1, 2, 4, 5, 6, 7, 8, 9`: explicit `NOT_CONFIGURED` policies.
- Semantic calculation results and a Baseplate-local numbered map are
  available. The map is separate from the d_st=3 pole report slots 1-100.

## Baseplate numbered output

Each item in JSON `baseplates` has its own `numbered_output` map:

| No. | Value |
|---:|---|
| 1 | Maximum combined moment at 0 m |
| 2 | Baseplate type |
| 3 | Plate width or diameter |
| 4 | Bolt pitch or PCD |
| 5 | Plate thickness |
| 6 | Bolt diameter |
| 7 | Total bolt count |
| 8 | Tension-side bolt count |
| 9 | Concrete strength Fc |
| 10 | Rib angle, where applicable |
| 11 | Pole diameter at 0 m, Round type only |
| 12-21 | Type-specific report geometry |
| 22 | Bolt cross-section area per bolt |
| 23 | Tension force per bolt |
| 24-26 | Anchor stress, allowable, utilization |
| 27 | Allowable adhesion stress |
| 28-30 | Calculated, 20d, and required anchor lengths |
| 31-32 | Plate bending effect and unit |
| 33-35 | Plate stress, allowable, utilization |
| 36-38 | Anchor, plate, and overall status |

Slots which do not apply to a Baseplate type are `null`. This local numbering
can later be adapted when final red-number slots for a Baseplate PDF are
supplied.

Manual commands:

```bash
python manual_check.py --d-st 3 --output report-json
python manual_check.py --d-st 3 --output numbered-output
python manual_check.py --d-st 3 --output baseplate-reference
```

`baseplate-reference` runs the four supplied report examples and prints the
expected report stress, current Python stress, difference, semantic output,
and numbered output for each type.

## d_st = 3 calculator locations

| Baseplate type | Formula location |
|---|---|
| Square, 4 ribs, 4 bolts | `calculation/baseplate/standard_3/square_4_rib_4_bolt.py` |
| Square, 8 ribs, 4 bolts | `calculation/baseplate/standard_3/square_8_rib_4_bolt.py` |
| Square, 8 ribs, 8 bolts | `calculation/baseplate/standard_3/square_8_rib_8_bolt.py` |
| Round, 4 ribs, 4 bolts | `calculation/baseplate/standard_3/round_4_rib_4_bolt.py` |
| Tafubase | `calculation/baseplate/standard_3/tafubase.py` |
| Strongbase | `calculation/baseplate/standard_3/strongbase.py` |
| N Base | `calculation/baseplate/standard_3/n_base.py` |

## Responsibility boundary

`domain/baseplate.py` defines stable type identities. The standard policy
routes a type to its calculator. Each calculator receives the exact
`rounding_policy` held by its `DesignStandard`, so future d_st=3 formulas use
d_st=3 rounding without duplicating rounding rules.

The d_st=3 workflow evaluates the structure at 0 m, selects the largest
positive combined resultant moment, and supplies the actual base Pole diameter
to the Round Baseplate calculator. Input parameters, formula results, anchor
and plate safety checks, and the 20d minimum are represented as semantic data.

All intermediate results use Excel-compatible d_st=3 decimal rounding. Results
use one decimal except `S_Bp` (zero), bolt area and `fa` (two), and utilization
(three). A utilization below 1.0 is `O.K`; a value equal to or above 1.0 is
`N.G`.
