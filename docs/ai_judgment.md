# AI judgment

Where AI helped: A coding agent wrote the cleaning pipeline, SQL, margin and experiment analysis, forecast, dashboard and report. I used a second AI assistant to review its results and write its next instructions.

How it was checked: The second assistant recomputed the key figures from the raw CSVs, including 29,343 night orders, the experiment effects and all 12 answers, which matched. The pipeline also reconciles raw to clean totals and tests dashboard KPIs against SQL. These checks share definitions, so agreement does not prove the definitions are right.

Where AI was wrong: The reviewing assistant suggested that a literal reading of the brief gave a night margin with no cost of goods (+Rs 327.67 per order). The cost sheet's notes define net revenue as 22% x (GMV - discount) + delivery fee, so that reading was wrong. Separately, the coding agent's headline margin (-Rs 24.36) reverses margin on refunds, while question 6's wording does not (-Rs 21.52). We now show both and label them.

What I take from it: check AI output against the source files and the exact wording of the question.
