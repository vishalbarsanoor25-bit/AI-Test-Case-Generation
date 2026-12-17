# Demonstration Guide

## Preparation

1. Install dependencies:

```powershell
py -3 -m pip install -r requirements.txt
```

2. Install Ollama and download the model:

```powershell
ollama pull qwen2.5-coder:1.5b
ollama serve
```

3. Start Streamlit:

```powershell
py -3 -m streamlit run app.py
```

## Demonstration Sequence

### 1. Home Dashboard

Explain the workflow and show that progress begins empty until source data is loaded.

### 2. Upload Source Code

Upload:

```text
uploads/demo_calculator.py
```

Alternatively, paste the source into the text area and save it.

### 3. Source Code Analysis

Open **Source Code Analysis** and show:

- Function and class counts
- Maximum complexity
- Loops and conditions
- Exceptions
- Callable complexity table
- Risk areas
- Edge-case candidates

### 4. Generate Test Cases

Open **Generate Test Cases**, check Ollama, and generate pytest code.

Explain:

- The prompt includes source code and AST metadata.
- The model is run locally.
- The framework validates the generated Python syntax.
- The framework requires at least one `test_*` function.

### 5. Execute Test Cases

Open **Execute Test Cases** and set a 60-second timeout.

Explain that execution uses:

- A temporary workspace
- A non-shell subprocess
- Pytest
- Coverage.py
- JUnit XML

### 6. Prioritise Test Cases

Open **Prioritise Test Cases** and calculate scores.

Explain the weights:

- 20% coverage
- 20% complexity
- 20% risk
- 15% boundary conditions
- 15% execution result
- 10% defect potential

Show that failed tests receive a high execution score and that boundary/exception tests receive category bonuses.

### 7. Results and Reports

Open **Results and Reports** and show:

- Real KPI values
- Execution chart
- Priority chart
- Ranked test table
- JSON, CSV, and text downloads

## Suggested Screenshot Locations

Capture screenshots for:

1. Home dashboard.
2. Upload page.
3. AST analysis.
4. Generated pytest code.
5. Execution metrics.
6. Prioritisation table and chart.
7. Downloaded reports.

## Evidence Checklist

- Source filename and source lines.
- Number of AST functions and classes.
- Model availability check.
- Generated test count.
- JUnit pass/fail/skip values.
- Coverage percentage.
- Execution time.
- Priority class counts.
- Downloaded report file.
