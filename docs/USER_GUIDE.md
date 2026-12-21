# First investigation in SigmaForge

## Start and check

Follow the [README](../README.md) for installation. On Windows double-click Start-SigmaForge.bat. Leave its console open. Visit http://127.0.0.1:5173/ and check System health. Overview totals come from retained records. Settings changes the accent and default quantity for this browser.

## Build and validate

1. In Rule Builder enter **Detect suspicious PowerShell execution.** and select Generate rule. A supported phrase takes priority over the template menu. To choose a template instead, clear the phrase. Optional metadata overrides apply on generation. Blank fields use defaults.
2. Read the YAML. This rule checks for a Word parent and a PowerShell image. It cannot establish intent. Use the preview to inspect keys, or copy or download the draft. Generating again replaces the draft.
3. Validate. A local check can reject unsupported syntax before pySigma runs. An accepted structure can still lack a source adapter. A current revision test means a saved test used the same YAML. It says nothing about how well that test performed.
4. Choose Save rule. Rule Validator can also import or paste a self-contained YAML stream. Keep its UUID when updating a saved rule. Use Duplicate for a fresh ID. Search Rule Library by title, fields or tag and filter by category, severity or validation. Expand a title for details. Confirm deletion only when intended.

## Generate and compare

1. Choose Test rule in the library. In Detection Lab choose Generate new logs. Set the scenario to Suspicious PowerShell, quantity 10, seed 42 and suspicious activity 30%. Select Generate logs.
2. Inspect a record by selecting the event ID. Use JSON or JSONL to save synthetic events. To load them again, choose Import and confirm they are synthetic. Select a saved dataset and Load dataset to inspect a prior batch.
3. Open the lab, check the selected rule and dataset and run the test. You may also paste custom YAML. A test is saved automatically. Inspect the rule snapshot and examine both Matched and Unmatched tables. Review the saved result title and time before comparing runs.
4. In this sample, four records match. Three are labeled suspicious. One approved lookalike is a false positive. A false negative would be a suspicious row in Unmatched. The other six records are true negatives. Precision asks how often a match is right. Recall asks how many suspicious cases were found. An em dash indicates an undefined rate.
5. For a correlation, try **Detect 4 failed logins within 6 minutes** and Brute-force indicators. Choose enough events for four suspicious failures. One whole dataset contributes one prediction. A count of contributing events is not a count of true positives.

## Review, export and stop

MITRE ATT&CK lists eight selected techniques. Mapped means a rule carries the tag. Tested means a tagged snapshot ran. Review the scenario and outcomes before drawing conclusions. Official source links require the internet.

Use Reports or the saved result to export a PDF summary, CSV event decisions or full JSON snapshot. Browser download settings determine the destination. Use Test History to filter, inspect, rerun or delete a snapshot. Settings can clear all test history with confirmation. Deleting a dataset leaves saved tests intact.

Use Stop-SigmaForge.bat for the Windows launcher, Ctrl+C in each manual terminal or docker compose down for Compose.

## Troubleshooting

- **Missing dependencies** — follow the installation section again. If the project moved, recreate the virtual environment at the new path.
- **Port occupied** — stop your previous development session. Identify the owner before changing another service. The launcher never clears ports by killing arbitrary processes.
- **No connection** — check the launcher output and both loopback URLs. Use Refresh data and reload the browser after recovery. Restart after changing the database path.
- **No matches** — compare source, field spelling, grouping fields and timestamps with the rule. Check the selected scenario and count threshold.
- **Missing scores** — verify boolean label fields for every imported event. Imports lack scenario truth. Some rates are undefined when a class is absent.
- **Import rejected** — use the generator export as a model. Check size, duplicate IDs, supported fields and ISO timestamps with offsets. Use JSON arrays or one object per line.
- **Unexpected validation result** — check the [local Sigma limits](ARCHITECTURE.md). Unsupported ideas require a template or manual selection. Never paste real credentials or live security records.
