# d_st 3 Case 3 - Backend JSON and PDF Mapping

## Purpose

This document is the backend reference for the d_st 3 report case containing:

- one tapered upper Pole segment;
- one straight lowest Pole segment;
- one ArmPart;
- one Arm Object mounted on the Arm;
- one Overhead Wire;
- one evaluation at the lowest structure height, 0 m.

The endpoint must expose the semantic JSON objects first. `numbered_output` is
only an adapter that places the same values into numbered PDF positions.

## Data flow

```text
domain input
  -> Standard34CalculationWorkflow
  -> CalculationService
  -> Standard3OutputSource
  -> Standard3OutputMapper
  -> Standard3Output.to_dict()
  -> JSON endpoint response
```

Relevant implementation:

| Responsibility | File or object |
|---|---|
| Confirmed Case 3 input | `manual_check.build_d_st_3_input()` |
| Engineering workflow | `calculation.standard_34_workflow.Standard34CalculationWorkflow` |
| Application entry point | `application.calculation_service.CalculationService` |
| Report input DTO | `application.output.models.Standard3OutputSource` |
| d_st 3 mapper | `application.output.standard_3.Standard3OutputMapper` |
| JSON-ready output DTO | `application.output.models.Standard3Output` |

## Commands

Complete semantic endpoint payload plus the PDF adapter:

```powershell
python manual_check.py --d-st 3 --output report-json
```

Only PDF slots 1 through 100:

```powershell
python manual_check.py --d-st 3 --output numbered-output
```

Calculation inspection without report mapping:

```powershell
python manual_check.py --d-st 3 --output calculation
```

## Endpoint JSON structure

```json
{
  "design_standard": 3,
  "design_standard_name": "Old Lighting Pole",
  "schema_version": "1.0",
  "status": "READY",
  "conditions": {},
  "overhead_wires": [],
  "arms": [],
  "evaluated_positions": [],
  "numbered_output": {}
}
```

Use these semantic objects as the server/database/frontend contract:

| Object | Content |
|---|---|
| `conditions` | Wind speed, density, wind pressure, coefficients and allowable stress |
| `overhead_wires[]` | OHW input, line loads, fixed tension and wind tension |
| `arms[]` | Arm specification, mounted objects, local moments, stress and safety |
| `evaluated_positions[]` | Pole section, dynamic load rows, total loads, moments and safety |
| `numbered_output` | Fixed PDF Case 3 slots 1-100 |

Do not use `numbered_output` as the primary database model. Object counts can
grow, while this PDF template has only one Arm, one mounted object, one OHW and
two Pole row slots.

## PDF screenshot - conditions and OHW specification

![PDF mapping page 1 - numbers 1 to 11](assets/d_st_3_case3_mapping_page_1.png)

### Numbers 1-16

| No. | Semantic JSON source | Meaning | Unit |
|---:|---|---|---|
| 1 | `conditions.wind_speed_m_s` | Design wind speed | m/s |
| 2 | `conditions.air_density_kg_m3` | Air density | kg/m3 |
| 3 | `conditions.wind_pressure_n_m2` | Wind pressure | N/m2 |
| 4 | `conditions.pole_shape_factor` | Pole wind coefficient | - |
| 5 | `conditions.arm_object_shape_factor` | Lighting/Arm Object coefficient in report legend | - |
| 6 | `conditions.overhead_wire_shape_factor` | OHW coefficient in report legend | - |
| 7 | `conditions.short_term_allowable_bending_stress_n_mm2` | Short-term allowable bending stress | N/mm2 |
| 8 | `overhead_wires[0].name` | OHW name | - |
| 9 | `overhead_wires[0].diameter_mm` | OHW diameter | mm |
| 10 | `overhead_wires[0].mass_per_length_kg_m` | OHW mass per length | kg/m |
| 11 | `overhead_wires[0].span_length_m` | OHW span | m |
| 12 | `overhead_wires[0].sag_ratio_percent` | Sag ratio | % |
| 13 | `overhead_wires[0].span_length_m` | Span repeated in tension section | m |
| 14 | `overhead_wires[0].fixed_tension_n` | Tension due to fix load | N |
| 15 | `overhead_wires[0].wind_tension_n` | Tension due to wind load | N |
| 16 | `overhead_wires[0].combined_wind_line_load_n_m` | Resultant OHW line load | N/m |

## PDF screenshot - Arm and Arm Object

![PDF mapping page 2 - numbers 12 to 49](assets/d_st_3_case3_mapping_page_2.png)

### Numbers 17-49

| No. | Semantic JSON source | Meaning | Unit |
|---:|---|---|---|
| 17 | `arms[0].diameter_mm` | Arm diameter | mm |
| 18 | `arms[0].thickness_mm` | Arm thickness | mm |
| 19 | `arms[0].material` | Arm material | - |
| 20 | `arms[0].specification.section_modulus_cm3` | Arm section modulus | cm3 |
| 21 | `arms[0].objects[0].name` | Arm Body name | - |
| 22 | `arms[0].objects[1].name` | First mounted Arm Object name | - |
| 23 | `arms[0].objects[0].fix_load_n` | Arm Body fix load | N |
| 24 | `arms[0].objects[1].fix_load_n` | Arm Object fix load | N |
| 25 | `arms[0].objects[0].quantity` | Arm Body fix-load quantity | pcs |
| 26 | `arms[0].objects[1].quantity` | Arm Object fix-load quantity | pcs |
| 27 | `arms[0].objects[0].fix_load_n` | Arm Body fix load after quantity | N |
| 28 | `arms[0].objects[1].fix_load_n` | Arm Object fix load after quantity | N |
| 29 | `arms[0].totals.fix_load_n` | Total ArmPart fix load | N |
| 30 | `arms[0].objects[0].projected_area_m2` | Arm Body projected area | m2 |
| 31 | `arms[0].objects[1].projected_area_m2` | Arm Object projected area | m2 |
| 32 | `arms[0].objects[0].wind_coefficient` | Arm Body coefficient | - |
| 33 | `arms[0].objects[1].wind_coefficient` | Arm Object coefficient | - |
| 34 | `arms[0].objects[0].wind_load_n` | Arm Body wind load | N |
| 35 | `arms[0].objects[1].wind_load_n` | Arm Object wind load | N |
| 36 | `arms[0].objects[0].quantity` | Arm Body wind-load quantity | pcs |
| 37 | `arms[0].objects[1].quantity` | Arm Object wind-load quantity | pcs |
| 38 | `arms[0].objects[0].wind_load_n` | Arm Body wind load after quantity | N |
| 39 | `arms[0].objects[1].wind_load_n` | Arm Object wind load after quantity | N |
| 40 | `arms[0].totals.wind_load_n` | Total ArmPart wind load | N |
| 41 | `arms[0].totals.moment_due_to_fix_load_nm` | Arm moment due to fix load | N.m |
| 42 | `arms[0].totals.moment_due_to_wind_load_nm` | Arm moment due to wind load | N.m |
| 43 | `arms[0].totals.combined_moment_nm` | Combined Arm moment | N.m |
| 44 | `arms[0].totals.bending_stress_n_mm2` | Arm bending stress in formula line | N/mm2 |
| 45 | `arms[0].totals.bending_stress_n_mm2` | Arm bending stress in utilization line | N/mm2 |
| 46 | `arms[0].totals.allowable_stress_n_mm2` | Arm allowable stress | N/mm2 |
| 47 | `arms[0].totals.utilization_ratio` | Arm safety factor/utilization | - |
| 48 | Derived from `arms[0].totals.status_code` | `< 1.0` for OK, `> 1.0` for NG | - |
| 49 | Derived from `arms[0].totals.status_code` | `・・・O.K` or `・・・N.G` | - |

`objects[0]` is always the Arm Body. Mounted Arm Objects start at index 1 and
are ordered from the farthest horizontal distance to the nearest support.

## PDF screenshot - Pole evaluation and summary

![PDF mapping page 3 - numbers 50 to 100](assets/d_st_3_case3_mapping_page_3.png)

### Numbers 50-53 - evaluated Pole section

| No. | Semantic JSON source | Meaning | Unit |
|---:|---|---|---|
| 50 | `evaluated_positions[0].diameter_mm` | Diameter at evaluation height | mm |
| 51 | `evaluated_positions[0].thickness_mm` | Thickness at evaluation height | mm |
| 52 | `evaluated_positions[0].material` | Pole material at evaluation height | - |
| 53 | `evaluated_positions[0].section_modulus_cm3` | Pole section modulus | cm3 |

### Dynamic Pole load rows

For this fixed Case 3 template, `evaluated_positions[0].load_rows` has this
order:

| Row index | `source_type` | Report row |
|---:|---|---|
| 0 | `ARM` | Total ArmPart |
| 1 | `OVERHEAD_WIRE` | OHW |
| 2 | `POLE` | Upper Pole |
| 3 | `POLE` | Lowest Pole |

Names are read from `load_rows[index].name`. They are not stored in numbered
slots 54-57.

### Numbers 54-87 - Pole load table

| No. | Semantic JSON source | Meaning | Unit |
|---:|---|---|---|
| 54 | `load_rows[0].fix_load_n` | Unit fix load ArmPart | N |
| 55 | `load_rows[1].fix_load_n` | Unit fix load OHW | N |
| 56 | `load_rows[2].fix_load_n` | Unit fix load upper Pole | N |
| 57 | `load_rows[3].fix_load_n` | Unit fix load lowest Pole | N |
| 58 | `load_rows[0].quantity` | Fix-load quantity ArmPart | pcs |
| 59 | `load_rows[1].quantity` | Fix-load quantity OHW | pcs |
| 60 | `load_rows[2].quantity` | Fix-load quantity upper Pole | pcs |
| 61 | `load_rows[3].quantity` | Fix-load quantity lowest Pole | pcs |
| 62 | `load_rows[0].fix_load_n` | ArmPart fix load after quantity | N |
| 63 | `load_rows[1].fix_load_n` | OHW fix load after quantity | N |
| 64 | `load_rows[2].fix_load_n` | Upper Pole fix load after quantity | N |
| 65 | `load_rows[3].fix_load_n` | Lowest Pole fix load after quantity | N |
| 66 | `evaluated_positions[0].totals.vertical_fix_load_n` | Total vertical fix load | N |
| 67 | `null` | ArmPart projected area is blank in Pole table | - |
| 68 | `load_rows[1].projected_area_m2` | OHW projected area | m2 |
| 69 | `load_rows[2].projected_area_m2` | Upper Pole projected area | m2 |
| 70 | `load_rows[3].projected_area_m2` | Lowest Pole projected area | m2 |
| 71 | `null` | ArmPart coefficient is blank in Pole table | - |
| 72 | `load_rows[1].wind_coefficient` | OHW coefficient | - |
| 73 | `load_rows[2].wind_coefficient` | Upper Pole coefficient | - |
| 74 | `load_rows[3].wind_coefficient` | Lowest Pole coefficient | - |
| 75 | `load_rows[0].wind_load_n` | Unit wind load ArmPart | N |
| 76 | `load_rows[1].wind_load_n` | Unit wind load OHW | N |
| 77 | `load_rows[2].wind_load_n` | Unit wind load upper Pole | N |
| 78 | `load_rows[3].wind_load_n` | Unit wind load lowest Pole | N |
| 79 | `load_rows[0].quantity` | Wind-load quantity ArmPart | pcs |
| 80 | `load_rows[1].quantity` | Wind-load quantity OHW | pcs |
| 81 | `load_rows[2].quantity` | Wind-load quantity upper Pole | pcs |
| 82 | `load_rows[3].quantity` | Wind-load quantity lowest Pole | pcs |
| 83 | `load_rows[0].wind_load_n` | ArmPart wind load after quantity | N |
| 84 | `load_rows[1].wind_load_n` | OHW wind load after quantity | N |
| 85 | `load_rows[2].wind_load_n` | Upper Pole wind load after quantity | N |
| 86 | `load_rows[3].wind_load_n` | Lowest Pole wind load after quantity | N |
| 87 | `evaluated_positions[0].totals.ordinary_wind_load_n` | Total ordinary wind load | N |

### Numbers 88-100 - Pole moment, stress and summary

| No. | Semantic JSON source | Meaning | Unit |
|---:|---|---|---|
| 88 | `evaluated_positions[0].totals.moment_due_to_arm_fix_load_nm` | Moment due to Arm fix load | N.m |
| 89 | `evaluated_positions[0].totals.ordinary_wind_moment_nm` | Ordinary wind moment | N.m |
| 90 | `evaluated_positions[0].totals.wire_tension_moment_nm` | OHW tension moment | N.m |
| 91 | `evaluated_positions[0].totals.combined_moment_nm` | Combined resultant moment | N.m |
| 92 | `evaluated_positions[0].totals.bending_stress_n_mm2` | Pole stress in formula line | N/mm2 |
| 93 | `evaluated_positions[0].totals.bending_stress_n_mm2` | Pole stress in utilization line | N/mm2 |
| 94 | `evaluated_positions[0].totals.allowable_stress_n_mm2` | Pole allowable stress | N/mm2 |
| 95 | `evaluated_positions[0].totals.utilization_ratio` | Pole safety factor/utilization | - |
| 96 | Derived from `evaluated_positions[0].totals.status_code` | `< 1.0` for OK, `> 1.0` for NG | - |
| 97 | Derived from `evaluated_positions[0].totals.status_code` | `・・・O.K` or `・・・N.G` | - |
| 98 | `evaluated_positions[0].totals.vertical_fix_load_n` | Summary vertical load | N |
| 99 | `evaluated_positions[0].totals.resultant_horizontal_load_n` | Summary resultant horizontal load | N |
| 100 | `evaluated_positions[0].totals.combined_moment_nm` | Summary combined moment | N.m |

## Original PDF explanation pages

![PDF descriptions page 4 - numbers 1 to 36](assets/d_st_3_case3_mapping_page_4.png)

![PDF descriptions page 5 - numbers 37 to 74](assets/d_st_3_case3_mapping_page_5.png)

![PDF descriptions page 6 - numbers 75 to 100](assets/d_st_3_case3_mapping_page_6.png)

## Backend rules

1. Return semantic JSON keys with units. Do not rename engineering fields into
   ambiguous keys such as `load`, `moment`, or `stress`.
2. Use `status_code` (`OK` or `NG`) for logic and styling.
3. Use `status_display` (`O.K` or `N.G`) or numbered values 49/97 only for
   legacy report text.
4. Keep `null` for numbered fields 67 and 71. They intentionally generate blank
   cells in the Pole table.
5. Use semantic arrays when there are multiple Arms, Arm Objects, OHWs or Pole
   segments. Do not truncate domain data to fit the fixed Case 3 PDF.
6. `numbered_output` keys become JSON strings after `to_dict()`, for example
   `"1"` and `"100"`.
7. JSON may encode `・・・O.K` as `\u30fb\u30fb\u30fbO.K`; a JSON parser restores
   the same Unicode text.

## Current Case 3 reference values

| Result | Value |
|---|---:|
| Wind speed | 60.0 m/s |
| Wind pressure | 2214.0 N/m2 |
| Arm total fix load | 146.7 N |
| Arm total wind load | 304.8 N |
| Arm combined moment | 59.1 N.m |
| Arm stress | 6.5 N/mm2 |
| Arm utilization | 0.028 |
| Total vertical load | 1343.4 N |
| Resultant horizontal load | 2623.7 N |
| Pole combined moment | 13992.1 N.m |
| Pole stress | 155.8 N/mm2 |
| Pole utilization | 0.663 |
| Pole status | OK |

The source input uses OHW mass `0.19 kg/m`. If the report reference uses
`0.195 kg/m`, fixed tension and supported OHW fix load will differ. That is an
input difference, not a mapper difference.
