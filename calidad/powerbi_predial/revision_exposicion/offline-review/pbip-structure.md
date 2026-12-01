# Power BI PBIP Structure

Readiness: **Strong** (85/100)
Roundtrip status: **Warning**
PBIP files: 1
Semantic model directories: 1
Report directories: 1
TMDL files: 0
Report metadata files: 2
Model metadata files: 2
Platform metadata files: 0

## Checks

- [Pass] PBIP entry point: A .pbip file is required as the source-controlled Desktop project entry point.
- [Pass] Semantic model folder: A *.SemanticModel folder is expected for realistic PBIP round-trip validation.
- [Pass] Semantic model definition: TMDL files, model.bim, or definition.pbism should be present for model round-tripping.
- [Pass] Report folder: A *.Report folder is expected when validating report layout round-tripping.
- [Pass] Report definition: Report metadata such as definition.pbir or report.json should be present.
- [Warn] Platform metadata: .platform files are usually present in complete PBIP artifacts.

## Roundtrip plan

- Validate PBIP entry point, *.SemanticModel, semantic definition files, and *.Report metadata.
- Run the trust release gate and resolve No-Go checks before producing a PBIX candidate.
- Compile with pbi-tools when available, otherwise open the PBIP in Power BI Desktop and Save As PBIX.
- Reopen the produced PBIX and rerun semantic tests plus live validation before any publishing step.

## Recommendations

- Include .platform metadata from Desktop/Git export to improve PBIP completeness checks.

