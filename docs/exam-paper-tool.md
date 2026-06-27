# Exam Paper Conversion Tool

`brailix-exam` is a focused command-line workflow for Chinese math exam papers.
It defaults to National Common Braille (`cn_ncb`), reads a Word paper, lets
brailix translate extracted MathType / OMML formulas through the math backend,
and writes review/import files.

```powershell
brailix-exam "C:\盲七数学寒假作业（解答题）.docx" -o C:\temp\paper-out -y
```

Outputs:

- `*.unicode.txt`: Unicode braille, easier to review in a text editor.
- `*.asc`: NABCC ASCII braille intended for Sunshine BrailleWord ASCII import.
- `*.brf`: same NABCC payload with a BRF suffix for embosser-style workflows.
- `*.debug.json`: conversion metadata, warning list, and extracted inline math count.

If the input path is omitted, the tool prompts interactively:

```powershell
brailix-exam
```

Useful options:

- `--basename NAME`: choose the output file stem.
- `--no-brf`: only write `*.unicode.txt`, `*.asc`, and `*.debug.json`.
- `-p cn_current`: use Current Chinese Braille instead of Common Chinese Braille.

The current implementation is not OCR. It handles the common 学科网/Word pattern
where formulas look like pictures but are backed by embedded MathType or Word math
objects. Pure screenshot formulas still need a later OCR/manual correction pass.
