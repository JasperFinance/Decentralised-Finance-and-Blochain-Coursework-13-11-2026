UCL S&P 500 starter pack
Updated 23 October 2026

Start here

Read UCL_SP500_Starter_Primer.pdf. Pages 4 and 5 contain the four Python
examples. Open UCL_SP500_Starter_Notebook.ipynb in a Python 3 notebook
environment and run its cells from top to bottom. Each explanation is paired
with a code cell and its saved output. Cell 3 uses values from cell 2.

Alternatively, copy each complete block from the PDF into a separate notebook
code cell. Preserve indentation and exclude the expected-output paragraph.
PDF viewers differ in how they copy whitespace. If copying adds an indent to
every line, use the notebook or UCL_SP500_Starter_Examples.py instead.

The calculations use Python's standard library. They require no data download,
API key or third-party Python package. A notebook environment is required to
open the notebook interactively. The plain Python file runs independently.

Learning goals

1. Reproduce unchanged-price error and the assignment accuracy score.
2. Distinguish 21 closes from 20 return intervals and percentages from decimals.
3. Convert an illustrative predicted return into index points.
4. Distinguish observation time, publication time and a completed target.

Change one value at a time in a copied cell. Predict the effect, run the cell,
then explain the output in your own words. Restore the original values before
proceeding. Cells 1 to 3 fit the first session. Cell 4 is a short follow-up.

Evidence boundaries

Cell 1 reuses the previously verified historical FRED levels from the first
session. This pack does not retrieve them again. Historical publication times
were unavailable. The earlier functionality check assumed a twelve-hour
publication lag and does not establish forecasting skill.

Cells 2 and 3 use invented prices and coefficients. There is no regression fit,
model selection or binding forecast. Cell 4 uses invented publication times
and timezone-aware UTC timestamps for a November example. These timestamps
are not release evidence. A full historical workflow needs named timezones,
verified trading calendars and source publication evidence.

The next practical task is the authorised price-index export and its metadata,
followed by a group-agreed chronological evaluation design. An attractive
worked example is not evidence of predictive ability.

Included files

UCL_SP500_Starter_Primer.pdf         Five-page reading copy.
UCL_SP500_Starter_Primer.tex         Editable LaTeX source in the house style.
UCL_SP500_Starter_Notebook.ipynb     Four explanation/code pairs, with outputs.
UCL_SP500_Starter_Examples.py        The same four code blocks as a plain file.
tests/test_primer_examples.py       Sixteen executable checks.
README_Starter.txt                 These instructions and validation record.

Validation record

Python 3.12.14. pytest 9.1.1 was used for development checks only.
All four notebook code cells executed sequentially in a fresh namespace.
Sixteen pytest cases passed. Coverage includes independent exact arithmetic,
score flooring, invalid price levels, return intervals, decimal units, negative
momentum, return-to-level conversion, the publication boundary, incomplete
training outcomes and identical notebook/LaTeX code blocks.

Actual development test invocation
PYTHONPATH=/workspace/scratch/ba2efb2938bf/test_dependencies python -m pytest output/pdf/tests -q
Result
16 passed

The temporary PYTHONPATH above points to the development installation of
pytest. It is not needed for the examples. To rerun tests on another machine,
install pytest in your development environment and, from this pack's folder,
run python -m pytest tests -q.

The final five PDF pages were rendered and visually inspected. Text extracted
using pdftotext preserved all four code blocks after removing their common
left margin. The extracted blocks matched the notebook and executed in order.
Clipboard behaviour in every PDF viewer has not been tested.

Observed output
Unchanged forecast = 6279.35
Error = 0.313112 per cent
Accuracy marks = 48.43
Number of closes = 21
Latest close = 5200.00
Momentum = 4.00 per cent
Factor contribution = 0.002
Predicted return = 0.003
Illustrative level = 5215.60
Published before noon = True
Published after noon = False
Incomplete training target = False

Keep the supplied notebook unchanged as an evidence copy. Save experiments in
a separate copy with the date and author. Preserve prompts, actual inputs,
outputs, checks and the group's decisions for the eventual AI-use evidence.
This starter pack supplements, rather than replaces, the original coursework
brief and the first-session evidence package.
