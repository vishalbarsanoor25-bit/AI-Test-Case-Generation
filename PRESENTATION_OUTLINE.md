# Presentation Outline

## Slide 1: Project Title

**Generative AI Based Framework for Automated Software Test Case Generation and Prioritisation**

- Final-year academic project
- Python, Ollama, Streamlit, Pytest, AST, Coverage.py

## Slide 2: Problem Statement

- Manual test creation is slow.
- Boundary and exception paths are often missed.
- Test execution is not always prioritised.
- Defect-critical areas need faster attention.

## Slide 3: Existing Challenges

- Large manual test effort.
- Incomplete risk coverage.
- Limited explainability in prioritisation.
- Expensive or unavailable cloud AI services.

## Slide 4: Objectives

- Analyse Python source.
- Generate grounded tests.
- Execute tests automatically.
- Measure real coverage.
- Rank tests by risk and defect potential.
- Produce reports.

## Slide 5: Proposed System

Source upload -> AST analysis -> Ollama generation -> temporary Pytest execution -> prioritisation -> dashboard/report.

## Slide 6: System Architecture

Display the Streamlit frontend, backend modules, local Ollama service, temporary test workspace, and report artifacts.

## Slide 7: Module 1 — Source Management

- Upload or paste source.
- Validate extension, encoding, size, and syntax.
- Display line numbers.

## Slide 8: Module 2 — AST Analysis

- Functions and classes.
- Methods and arguments.
- Loops and conditions.
- Exception handlers.
- Complexity and risk.
- Edge-case candidates.

## Slide 9: Module 3 — AI Generation

- `qwen2.5-coder:1.5b`
- Ollama endpoint `http://localhost:11434`
- Positive, negative, boundary, edge, and exception tests.
- Generated source is syntax-validated.

## Slide 10: Module 4 — Automated Execution

- Temporary directory.
- Shell-disabled subprocess.
- Pytest timeout.
- Coverage.py.
- JUnit XML.
- Pass/fail/skip/error metrics.

## Slide 11: Module 5 — Prioritisation Algorithm

| Factor | Weight |
|---|---:|
| Coverage | 20% |
| Complexity | 20% |
| Risk | 20% |
| Boundary conditions | 15% |
| Execution result | 15% |
| Defect potential | 10% |

Classify as High, Medium, or Low priority.

## Slide 12: Dashboard

- Generated test count.
- Passed and failed tests.
- Coverage percentage.
- Success rate.
- Priority distribution.
- Execution chart.
- Download controls.

## Slide 13: Tools and Technologies

- Python
- Streamlit
- Ollama
- Pywen 2.5 Coder
- AST
- Pytest
- Coverage.py
- Requests
- Plotly

## Slide 14: Demonstration

Suggested sequence:

1. Open Upload Source Code.
2. Upload `uploads/demo_calculator.py`.
3. Open Source Code Analysis.
4. Generate tests.
5. Execute tests.
6. Calculate priority scores.
7. Open Results and Reports.
8. Download a JSON or CSV report.

## Slide 15: Results

Use actual project screenshots and real test outputs. Report:

- Total tests generated.
- Passed and failed counts.
- Success rate.
- Coverage.
- Execution time.
- Priority distribution.

Do not use dummy values in final submission.

## Slide 16: Limitations

- AI output requires human verification.
- Dynamic behavior is difficult to infer statically.
- External services may require mocks or fixtures.
- Ollama requires local resources.
- Coverage depends on the selected test run.

## Slide 17: Future Enhancements

- Persistent history.
- Mutation testing.
- CI/CD integration.
- GitHub import.
- PDF/SARIF export.
- Branch-level prioritisation.
- Multi-user authentication.

## Slide 18: Conclusion

The framework reduces manual test-writing effort and provides a local, explainable, modular, and evidence-based approach to automated test generation and prioritisation.

# Viva Questions

1. Why is the Ollama model suitable for this project?
2. What is the purpose of AST analysis?
3. How is cyclomatic complexity approximated?
4. Why is generated test code validated with AST?
5. How does the temporary execution directory improve safety?
6. Why is shell execution disabled?
7. How is code coverage measured?
8. What are JUnit XML results used for?
9. How is a test priority score calculated?
10. Why are failed tests given higher execution priority?
11. What is the difference between an error and a failure?
12. How does Coverage.py avoid dummy results?
13. How are boundary-value tests identified?
14. What happens if Ollama is unavailable?
15. What are the limitations of AST-only analysis?
16. How can persistent history improve prioritisation?
17. How would mutation testing improve the framework?
18. Which report formats does the project provide?
