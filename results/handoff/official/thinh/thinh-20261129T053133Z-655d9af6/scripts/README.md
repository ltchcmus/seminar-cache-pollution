# Handoff scripts

The source remains seminar-v1.0.0 at 229d327f4a4653891805eb81c3e95fc902a2afc4. Run the Python utilities from a clean frozen checkout with its locked environment for verification and regeneration. audit_official.py accepts the verified results path, prepared-input root and new audit receipt path. regenerate_official.py accepts the verified results, a new output directory and a receipt path. compare_machines.py accepts the two verified official roots and an output Markdown path.

To regenerate the F4 and seminar documents, run build_f4_analysis.py and then build_seminar_materials.py from the publication checkout root with the locked Python environment. The adjacent attempt.json points to the published immutable results. These two scripts write only the derived handoff documents and figures.

The records in verification show the actual canonical audit and regeneration. The power monitor records a sleep interval after official measurement had ended. The verification processes resumed on AC and all exited successfully.
