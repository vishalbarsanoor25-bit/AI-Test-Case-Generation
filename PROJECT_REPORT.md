# Generative AI Based Framework for Automated Software Test Case Generation and Prioritisation

## 1. Abstract

Software testing is essential for identifying defects, but manually writing and prioritising test cases requires significant time and domain knowledge. This project presents a local, modular Python framework that uses Python AST analysis and the Ollama `qwen2.5-coder:1.5b` model to generate Pytest test cases automatically.

The framework accepts uploaded or pasted Python source code, identifies functions, classes, methods, loops, branches, exceptions, complexity, and risk areas, generates positive, negative, boundary, edge, and exception tests, executes them in an isolated temporary directory, and calculates Coverage.py and JUnit-based results. Test cases are ranked using a weighted prioritisation algorithm and displayed in a Streamlit dashboard.

## 2. Problem Statement

Manual test creation is time-consuming and often unevenly prioritised. Developers may test normal paths more frequently than boundary conditions or exception paths. The project addresses this problem by deriving testing context from source code and combining generative AI, static analysis, execution evidence, and prioritisation in one reusable framework.

## 3. Objectives

- Accept Python source code through file upload or direct paste.
- Validate source files and Python syntax.
- Analyse source code using the Python AST module.
- Identify functions, classes, methods, branches, loops, complexity, edge cases, and risks.
- Use a local Ollama model to generate appropriate Pytest code.
- Prevent generated code from being treated as valid unless it has Python syntax and test functions.
- Execute generated tests safely in a temporary workspace.
- Capture pass, fail, skip, error, coverage, timing, and JUnit information.
- Prioritise tests using transparent weighted criteria.
- Display an academic-quality dashboard and export reports.

## 4. Proposed System

The proposed system is organised as six modules:

1. **Source Code Upload:** validates and stores Python source.
2. **Source Code Analysis:** parses source code and calculates structural metrics.
3. **AI Test Generation:** builds a grounded prompt and calls Ollama.
4. **Automated Test Execution:** runs tests with Pytest and Coverage.py.
5. **Test Prioritisation:** ranks tests by weighted evidence.
6. **Dashboard and Reports:** presents KPIs, charts, tables, and downloads.

## 5. System Architecture

```text
                         Streamlit Frontend
                                |
                 +--------------+--------------+
                 |                             |
          Source Manager                 Session State
                 |                             |
          AST Code Analyzer                   |
                 |                             |
          Ollama API Client                  |
                 |                             |
          Pytest Executor ---------------- Dashboard
                 |
          Coverage and JUnit Reports
                 |
          Prioritisation Engine
                 |
          JSON, CSV, and Text Reports
```

## 6. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Frontend | Streamlit |
| Generative AI | Local Ollama |
| AI model | qwen2.5-coder:1.5b |
| Static analysis | Python AST |
| Testing | Pytest |
| Coverage | Coverage.py |
| Visualisation | Plotly and Streamlit |
| API communication | Requests |
| Report formats | JSON, CSV, text, JUnit XML |

## 7. Module Design

### 7.1 Source Code Upload

The source manager validates:

- Extension must be `.py`.
- Payload must be non-empty.
- File size must not exceed 1 MB.
- Content must be valid UTF-8.
- Source must parse as valid Python.

### 7.2 Source Code Analysis

The AST analyzer identifies:

- Module functions
- Classes and methods
- Arguments
- Loops
- Conditional statements
- Exception handlers
- Collection handling
- Raise and assertion paths
- Subscript boundaries
- Approximate cyclomatic complexity

A complexity-based risk classification is:

- Low: complexity below 6
- Medium: complexity from 6 to 11
- High: complexity 12 or greater

### 7.3 AI Test Generation

The generator sends source code and AST metadata to the local Ollama chat endpoint. The prompt requires executable Pytest code only and instructs the model not to invent expected outcomes. Generated text is extracted from an optional Python fence, parsed with AST, checked for test functions, and saved under `generated_tests/`.

### 7.4 Test Execution

Execution creates a temporary workspace and writes:

- The source module
- The generated test module

The subprocess:

- Uses Python rather than a shell.
- Sets `PYTHONPATH` to the temporary workspace.
- Disables bytecode output.
- Disables external Pytest plugin autoload.
- Applies a configurable timeout.
- Runs Pytest under Coverage.py.
- Writes JUnit XML.

### 7.5 Test Prioritisation

Each test receives a score from 0 to 100 using the following weights:

| Factor | Weight |
|---|---:|
| Coverage | 20% |
| Complexity | 20% |
| Risk | 20% |
| Boundary or negative category | 15% |
| Execution result | 15% |
| Defect-detection potential | 10% |

Classification:

- 70–100: High Priority
- 40–69: Medium Priority
- 0–39: Low Priority

Test cases are sorted in descending priority order. The UI provides the score and a short reason for each rank.

## 8. Flow of Execution

1. The user uploads or pastes Python source.
2. The source manager validates and saves it.
3. The AST analyzer extracts structure and risk context.
4. Ollama receives the prompt and generates test code.
5. The generated code is syntax-validated.
6. The framework executes tests in isolation.
7. JUnit XML and Coverage.py data are collected.
8. The prioritisation engine calculates weighted scores.
9. The dashboard shows progress and final results.
10. The user downloads JSON, CSV, text, JUnit, or coverage reports.

## 9. Testing

The project includes focused Pytest tests for:

- Source validation
- UTF-8 upload decoding
- AST counting
- Complexity calculation
- Test-code extraction
- Duplicate test detection
- Real passing and failing temporary test runs
- JUnit parsing
- Priority ordering
- Priority classification
- JSON, text, and CSV report generation

## 10. Expected Outcomes

- Less manual work in generating initial test suites.
- Better boundary, negative, and exception coverage.
- Visible static risk areas.
- Repeatable isolated execution.
- Coverage and success metrics based on real runs rather than simulated data.
- Prioritised test execution based on explainable scoring.

## 11. Limitations

- AI output can still require human review.
- AST analysis cannot fully understand dynamic runtime behavior.
- Model quality and local hardware affect generation speed.
- Coverage.py is based on the isolated run and not historical repository coverage.
- External services may require fixtures or mocking.
- The framework assists testing but does not guarantee defect-free software.

## 12. Future Enhancements

- Persistent execution history across sessions.
- Mutation testing.
- Source-diff-based regression selection.
- GitHub repository import.
- CI/CD integration.
- PDF and SARIF reports.
- Branch-level coverage prioritisation.
- Multi-model Ollama configuration.
- Authentication and multi-user projects.

## 13. Conclusion

The project demonstrates an end-to-end local AI-assisted testing workflow. It combines deterministic static analysis with generative test creation and evidence-based prioritisation, while keeping all model processing on the local machine and avoiding cloud API costs.

## 14. References

- Python AST documentation
- Pytest documentation
- Coverage.py documentation
- Ollama API documentation
- Streamlit documentation
- Plotly documentation
