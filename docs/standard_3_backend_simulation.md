# d_st 3 Backend Simulation - Arm and Overhead Wire

## Purpose

`standard_3_backend_simulation.py` is a standalone, executable example for the
confirmed d_st 3 case containing:

- two Pole segments;
- one round straight Arm;
- one Arm Object;
- one Overhead Wire;
- one Pole evaluation at 0 m.

It does not import, replace, or mutate the scenario in `manual_check.py`.

## Backend entry points

### 1. Build the confirmed input

```python
from standard_3_backend_simulation import build_standard_3_arm_ohw_input

simulation_input = build_standard_3_arm_ohw_input()
```

The returned `Standard3ArmOhwSimulationInput` contains the immutable domain
objects required by the workflow.

### 2. Inspect calculation results and mapped report output

```python
from standard_3_backend_simulation import run_standard_3_arm_ohw_simulation

result = run_standard_3_arm_ohw_simulation()

calculation_results = result.calculation_results
report_output = result.report_output
payload = result.to_dict()
```

`calculation_results` is the engineering result. `report_output` is the typed
d_st 3 output DTO. `payload` is the JSON-ready report object.

### 3. Generate only the endpoint payload

```python
from standard_3_backend_simulation import (
    generate_standard_3_arm_ohw_report_payload,
)

payload = generate_standard_3_arm_ohw_report_payload()
```

A backend controller should return `payload`; it should not serialize raw
calculation dataclasses and invent another field mapping.

Framework example:

```python
@router.get("/calculations/d-st-3/simulation")
def get_standard_3_simulation():
    return generate_standard_3_arm_ohw_report_payload()
```

The calculation repository does not define this HTTP route. The backend owns
the framework-specific controller and only calls the function above.

## Payload groups and report use

| Payload field | Report content |
|---|---|
| `conditions` | wind speed, density, wind pressure, coefficients, allowable |
| `overhead_wires` | OHW specification, line load, fixed and wind tension |
| `arms` | Arm specification, Arm Object rows, moments, stress, safety |
| `evaluated_positions` | Pole load rows, total loads, moments, stress, safety |
| `numbered_output` | flattened legacy report cells keyed by report number |

The descriptive groups should be used for API integration. `numbered_output`
exists only for a legacy numbered report template.

## Confirmed target values available in the payload

```text
wind speed                  = 60.0 m/s
wind pressure               = 2214.0 N/m2
Arm total fix load          = 146.7 N
Arm total wind load         = 304.8 N
Arm combined moment         = 59.1 N.m
Arm bending stress          = 6.5 N/mm2
Arm utilization             = 0.028
resultant horizontal load   = 2623.7 N
Pole combined moment        = 13992.1 N.m
Pole bending stress         = 155.8 N/mm2
Pole utilization            = 0.663
Pole status                 = OK
```

## Reference-input difference to the PDF

The supplied input image specifies OHW line weight `1.86 N/m`, equivalent to
approximately `0.19 kg/m` with the confirmed gravity constant. The reference
PDF text shows `0.195 kg/m` and therefore reports:

```text
fixed tension = 79.7 N
supported OHW fix load = 9.6 N
```

The standalone simulation follows the supplied input image and existing
confirmed manual scenario:

```text
mass per length = 0.19 kg/m
line fix load = 1.86 N/m
fixed tension = 77.5 N
supported OHW fix load = 9.3 N
```

This is an input difference, not an output-mapper difference.

## Command-line check

From the `python_calc` directory:

```powershell
python standard_3_backend_simulation.py
```

The command prints the complete JSON-ready report payload.

The same confirmed input is also available through `manual_check.py`:

```powershell
python manual_check.py --d-st 3 --output report-json
python manual_check.py --d-st 3 --output numbered-output
```

The first command prints semantic collections and the numbered adapter. The
second prints only Case 3 report slots `1` through `100`.
