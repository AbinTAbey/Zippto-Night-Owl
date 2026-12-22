# AI verification journal

Dataset v1.1 added the questions and a README. The data files are unchanged.

- The first profiling run called `fetchone()` on a DuckDB 2 relation and stopped. I switched scalar reads to the executed cursor and reran the pipeline.
- Nested quoting broke Stage 1 edit commands before they wrote the intended files. I switched to direct patches and completed the edits.
- I initially compared a pre/post daytime estimate limited to users with deliveries against the post-launch intent-to-treat estimate. I corrected the comparison by reporting the post-launch effect and the pre/post change for all assigned users, with the delivery-only estimate labeled as a sensitivity check.
- The first brief-margin query failed its independent check on integer week filters. I cast the week parameter to text so integer weeks and the Post-launch option use the same SQL filter.
- An early M3 query treated the Q8 alternative as a share of repeat orders. I corrected it to count two or more deliveries at any hour among night-active customers.
- The first question-bank comparison formatted Q10's integer count with a decimal suffix. I corrected the formatter to display an integer.
