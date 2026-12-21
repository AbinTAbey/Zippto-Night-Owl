# AI verification journal
- Inspected the archive directly. Seven inputs, no questions, item table or promo master. Kept the twelve question slots open at the owner's request.
- Examined repeated IDs before picking a keep rule. Raw variants differ in city spelling and timestamp representation. The pipeline asserts semantic agreement after normalization.
- Checked signed refund magnitudes against their parents. Most are partial, so the model uses the observed adjustment rather than reversing the whole sale.
- Real implementation mistake: the first profiling run tried fetchone() on a DuckDB 2 relation. It stopped before producing findings. Switched scalar reads to the executed cursor and reran the pipeline.
- Built the economics at order grain and independently reconstructed post-night orders, total contribution, conversion lift and delivered GMV in pandas from the raw CSVs. report/qa.csv records both estimates.
- Tested dashboard measures against pandas under four filter combinations, including an empty pre-launch night selection. Checked all scheduled store-night expenses against allocated costs.
- Compared allocated and variable experiment margin because common fixed costs can make an extra order look more expensive than it is. The two measures answer different decisions.
