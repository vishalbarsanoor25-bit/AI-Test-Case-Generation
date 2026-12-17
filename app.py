"""Streamlit entry point for the AI Software Test Framework."""

from __future__ import annotations

import json
import hashlib
from pathlib import Path

import streamlit as st

from modules.code_analyzer import analyze_source
from modules.ai_generator import (
    GeneratedTestError,
    OllamaUnavailableError,
    ensure_model_available,
    generate_tests_with_ollama,
    save_generated_tests,
)
from modules.test_executor import TestExecutionError, execute_tests
from modules.prioritizer import prioritize_tests
from modules.report_generator import (
    build_report,
    prioritisation_csv,
    save_json_report,
    save_text_report,
)
from modules.source_manager import (
    SourceValidationError,
    decode_uploaded_python,
    save_source,
)
from modules.history_store import (
    clear_history,
    latest_test_statuses,
    load_history,
    record_execution,
)


PROJECT_ROOT = Path(__file__).resolve().parent
UPLOADS_DIR = PROJECT_ROOT / "uploads"
GENERATED_TESTS_DIR = PROJECT_ROOT / "generated_tests"
HISTORY_DIR = PROJECT_ROOT / "reports" / "history"

st.set_page_config(
    page_title="AI Test Framework",
    page_icon=":material/bug_report:",
    layout="wide",
)

st.session_state.setdefault("source_code", "")
st.session_state.setdefault("source_filename", "")
st.session_state.setdefault("analysis_result", None)
st.session_state.setdefault("generated_tests", "")
st.session_state.setdefault("generated_test_path", "")
st.session_state.setdefault("execution_result", None)
st.session_state.setdefault("prioritized_tests", [])
st.session_state.setdefault("generated_test_count", 0)
st.session_state.setdefault("generation_cache", {})


def reset_downstream_state() -> None:
    st.session_state.analysis_result = None
    st.session_state.generated_tests = ""
    st.session_state.generated_test_path = ""
    st.session_state.generated_test_count = 0
    st.session_state.execution_result = None
    st.session_state.prioritized_tests = []


def set_source(source: str, filename: str) -> bool:
    changed = (
        st.session_state.source_code != source
        or st.session_state.source_filename != filename
    )
    st.session_state.source_code = source
    st.session_state.source_filename = filename
    if changed:
        reset_downstream_state()
    return changed


def upload_page() -> None:
    st.title("Upload source code", anchor=False)
    st.caption("Module 1 - provide a Python file or paste source code directly.")

    tab_upload, tab_paste = st.tabs(["Upload .py file", "Paste source code"])

    with tab_upload:
        uploaded = st.file_uploader(
            "Python source file",
            type=["py"],
            accept_multiple_files=False,
            help="Maximum size: 1 MB. UTF-8 encoded Python source is required.",
        )
        if uploaded is not None:
            try:
                source = decode_uploaded_python(uploaded)
                saved = save_source(source, uploaded.name, UPLOADS_DIR)
                set_source(source, uploaded.name)
                st.success(f"Validated and saved: {saved.name}")
            except SourceValidationError as exc:
                st.error(str(exc), icon=":material/error:")

    with tab_paste:
        pasted = st.text_area(
            "Python source code",
            value=st.session_state.source_code,
            height=360,
            help="Paste one complete, syntactically valid Python module.",
        )
        filename = st.text_input(
            "Source filename",
            value=st.session_state.source_filename or "source.py",
        )
        if st.button("Validate and save", type="primary", icon=":material/save:", width="stretch"):
            try:
                saved = save_source(pasted, filename or "source.py", UPLOADS_DIR)
                set_source(pasted, saved.name)
                st.success(f"Validated and saved: {saved.name}")
            except SourceValidationError as exc:
                st.error(str(exc), icon=":material/error:")

    if st.session_state.source_code:
        st.subheader("Uploaded source")
        st.code(st.session_state.source_code, language="python", line_numbers=True)
        lines = len(st.session_state.source_code.splitlines())
        st.caption(
            f"{st.session_state.source_filename or 'source.py'} "
            f"- {lines} line{'s' if lines != 1 else ''}"
        )


def placeholder_page(title: str, description: str) -> None:
    st.title(title, anchor=False)
    st.info(description, icon=":material/construction:")


def generation_page() -> None:
    st.title("Generate test cases", anchor=False)
    st.caption("Module 3 - generate grounded pytest code with local Ollama.")

    if not st.session_state.source_code:
        st.warning("Upload or paste source code before generating tests.", icon=":material/warning:")
        return

    if st.session_state.analysis_result is None:
        try:
            st.session_state.analysis_result = analyze_source(
                st.session_state.source_code,
                st.session_state.source_filename or "source.py",
            )
        except (SyntaxError, ValueError) as exc:
            st.error(f"Run source analysis first: {exc}", icon=":material/error:")
            return

    left, right = st.columns([2, 1])
    with left:
        st.code(st.session_state.source_code, language="python", line_numbers=True, height=360)
    with right:
        st.metric("Source lines", len(st.session_state.source_code.splitlines()), border=True)
        st.metric("Detected functions", st.session_state.analysis_result.function_count, border=True)
        st.metric("Detected classes", st.session_state.analysis_result.class_count, border=True)

    model = st.text_input(
        "Ollama model",
        value="qwen2.5-coder:1.5b",
        on_change="ignore",
    )
    ollama_url = st.text_input(
        "Ollama API URL",
        value="http://localhost:11434",
        on_change="ignore",
    )
    timeout_seconds = st.number_input(
        "Generation timeout (seconds)",
        min_value=30,
        max_value=300,
        value=60,
        step=10,
    )

    with st.container(horizontal=True):
        check_button = st.button(
            "Check Ollama",
            icon=":material/network_check:",
            width="stretch",
        )
        generate_button = st.button(
            "Generate pytest cases",
            type="primary",
            icon=":material/auto_awesome:",
            width="stretch",
        )

    if check_button:
        try:
            ensure_model_available(ollama_url, model)
            st.success(
                f"Ollama is connected and model '{model}' is available.",
                icon=":material/check_circle:",
            )
        except OllamaUnavailableError as exc:
            st.error(str(exc), icon=":material/error:")

    if generate_button:
        with st.spinner("Generating tests with the local Ollama model..."):
            try:
                cache_key_source = (
                    st.session_state.source_code
                    + "\n"
                    + (st.session_state.source_filename or "source.py")
                    + "\n"
                    + ollama_url
                    + "\n"
                    + model
                    + "\n"
                    + str(timeout_seconds)
                )
                cache_key = hashlib.sha256(
                    cache_key_source.encode("utf-8")
                ).hexdigest()
                result = st.session_state.generation_cache.get(cache_key)
                if result is None:
                    result = generate_tests_with_ollama(
                        source_code=st.session_state.source_code,
                        source_filename=st.session_state.source_filename or "source.py",
                        analysis=st.session_state.analysis_result,
                        base_url=ollama_url,
                        model=model,
                        timeout=float(timeout_seconds),
                    )
                    st.session_state.generation_cache[cache_key] = result
                    if len(st.session_state.generation_cache) > 20:
                        oldest_key = next(iter(st.session_state.generation_cache))
                        del st.session_state.generation_cache[oldest_key]
                saved = save_generated_tests(
                    result.test_code,
                    st.session_state.source_filename or "source.py",
                    GENERATED_TESTS_DIR,
                    source_code=st.session_state.source_code,
                )
                st.session_state.generated_tests = result.test_code
                st.session_state.generated_test_path = str(saved)
                st.session_state.generated_test_count = result.test_count
                st.session_state.execution_result = None
                st.session_state.prioritized_tests = []
                st.success(
                    f"Generated {result.test_count} pytest test{'s' if result.test_count != 1 else ''}",
                    icon=":material/check_circle:",
                )
            except (OllamaUnavailableError, GeneratedTestError) as exc:
                st.error(str(exc), icon=":material/error:")

    if st.session_state.generated_tests:
        st.subheader("Generated pytest code")
        st.code(st.session_state.generated_tests, language="python", line_numbers=True, height=500)
        st.download_button(
            "Download generated tests",
            data=st.session_state.generated_tests,
            file_name=Path(st.session_state.generated_test_path).name
            if st.session_state.generated_test_path
            else "generated_tests.py",
            mime="text/x-python",
            icon=":material/download:",
            width="stretch",
        )


def analysis_page() -> None:
    st.title("Source code analysis", anchor=False)
    st.caption("Module 2 - Python AST structure, complexity, edge cases, and risk areas.")

    if not st.session_state.source_code:
        st.warning("Upload or paste source code before running analysis.", icon=":material/warning:")
        if st.button("Load demo source", icon=":material/code:", width="stretch"):
            demo_path = PROJECT_ROOT / "uploads" / "demo_calculator.py"
            if demo_path.exists():
                set_source(
                    demo_path.read_text(encoding="utf-8"),
                    demo_path.name,
                )
                st.rerun()
        return

    try:
        result = analyze_source(
            st.session_state.source_code,
            st.session_state.source_filename or "source.py",
        )
        st.session_state.analysis_result = result
    except (SyntaxError, ValueError) as exc:
        st.error(f"Analysis could not run: {exc}", icon=":material/error:")
        return

    metrics = st.columns(4)
    metrics[0].metric("Functions", result.function_count, border=True)
    metrics[1].metric("Classes", result.class_count, border=True)
    metrics[2].metric("Methods", result.method_count, border=True)
    metrics[3].metric("Max complexity", result.max_complexity, border=True)

    structure = st.columns(4)
    structure[0].metric("Lines", result.line_count, border=True)
    structure[1].metric("Loops", result.loop_count, border=True)
    structure[2].metric("Conditionals", result.conditional_count, border=True)
    structure[3].metric("Exception handlers", result.exception_handler_count, border=True)

    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Source code")
            st.code(st.session_state.source_code, language="python", line_numbers=True, height=430)

    with right:
        with st.container(border=True):
            st.subheader("Callable complexity")
            if result.functions:
                import pandas as pd

                callable_rows = [
                    {
                        "Name": item.name,
                        "Kind": item.kind,
                        "Line": item.line,
                        "Complexity": item.complexity,
                        "Loops": item.loops,
                        "Conditions": item.conditions,
                        "Risk": item.risk_level,
                    }
                    for item in result.functions
                ]
                st.dataframe(
                    pd.DataFrame(callable_rows),
                    hide_index=True,
                    alt="Function and method complexity analysis",
                )
            else:
                st.caption("No functions or methods found.")

            st.subheader("Risk areas")
            if result.risk_areas:
                for area in result.risk_areas[:12]:
                    st.markdown(
                        f"- **{area.risk_level}** - line {area.line}: "
                        f"`{area.area}` - {area.reason}"
                    )
            else:
                st.caption("No elevated AST risk areas detected.")

    if result.edge_cases:
        with st.expander("Possible edge cases", expanded=True):
            for edge_case in result.edge_cases[:30]:
                st.markdown(f"- {edge_case}")
    else:
        st.info("No obvious boundary, exception, index, or assertion paths were detected.")


def execution_page() -> None:
    st.title("Execute test cases", anchor=False)
    st.caption("Module 4 - isolated Pytest execution with Coverage.py and JUnit reporting.")

    if not st.session_state.source_code:
        st.warning("Upload source code before execution.", icon=":material/warning:")
        return
    if not st.session_state.generated_tests:
        st.warning("Generate test cases before execution.", icon=":material/warning:")
        return

    timeout_seconds = st.number_input(
        "Execution timeout (seconds)",
        min_value=10,
        max_value=600,
        value=60,
        step=10,
    )

    if st.button(
        "Run generated tests",
        type="primary",
        icon=":material/play_arrow:",
        width="stretch",
    ):
        with st.spinner("Running tests in an isolated temporary directory..."):
            try:
                result = execute_tests(
                    source_code=st.session_state.source_code,
                    source_filename=st.session_state.source_filename or "source.py",
                    test_code=st.session_state.generated_tests,
                    report_dir=PROJECT_ROOT / "reports",
                    timeout_seconds=float(timeout_seconds),
                )
                st.session_state.execution_result = result
                st.session_state.prioritized_tests = []
                record_execution(
                    HISTORY_DIR,
                    st.session_state.source_filename or "source.py",
                    result,
                )
            except TestExecutionError as exc:
                st.error(str(exc), icon=":material/error:")

    result = st.session_state.execution_result
    if result is None:
        return

    if result.timed_out:
        st.error(
            "The test run exceeded its execution timeout and was terminated.",
            icon=":material/timer_off:",
        )

    metrics = st.columns(7)
    metrics[0].metric("Passed", result.passed, border=True)
    metrics[1].metric("Failed", result.failed, border=True)
    metrics[2].metric("Skipped", result.skipped, border=True)
    metrics[3].metric("Coverage", f"{result.coverage_percent:.2f}%", border=True)
    metrics[4].metric("Success", f"{result.success_rate:.2f}%", border=True)
    metrics[5].metric("Branch coverage", f"{result.branch_percent:.2f}%", border=True)

    st.caption(
        f"{result.total} test cases | "
        f"{result.execution_time:.2f} seconds | "
        f"{result.errors} process errors"
    )

    if result.test_cases:
        import pandas as pd

        table = pd.DataFrame(
            [
                {
                    "Test": item.name,
                    "Class": item.classname,
                    "Status": item.status,
                    "Duration (s)": item.duration,
                    "Message": item.message,
                }
                for item in result.test_cases
            ]
        )
        st.dataframe(
            table,
            hide_index=True,
            alt="Detailed pytest execution results",
        )

    if result.stdout:
        with st.expander("Pytest standard output"):
            st.code(result.stdout, language="text")
    if result.stderr:
        with st.expander("Pytest errors"):
            st.code(result.stderr, language="text")


def prioritization_page() -> None:
    st.title("Prioritise test cases", anchor=False)
    st.caption("Module 5 - weighted ranking based on AST risk, coverage, boundaries, and execution.")

    if not st.session_state.generated_tests:
        st.warning("Generate test cases before prioritising.", icon=":material/warning:")
        return
    if st.session_state.analysis_result is None:
        st.warning("Run source analysis before prioritising.", icon=":material/warning:")
        return

    if st.button(
        "Calculate priority scores",
        type="primary",
        icon=":material/sort:",
        width="stretch",
    ):
        execution = st.session_state.execution_result
        previous_results = latest_test_statuses(
            HISTORY_DIR,
            st.session_state.source_filename or "source.py",
        )
        if execution is not None:
            for test_result in execution.test_cases:
                previous_results[test_result.name] = test_result.status
        st.session_state.prioritized_tests = prioritize_tests(
            test_code=st.session_state.generated_tests,
            analysis=st.session_state.analysis_result,
            execution=execution,
            previous_results=previous_results,
        )

    items = st.session_state.prioritized_tests
    if not items:
        st.info("No priority results yet. Calculate scores to rank the generated tests.")
        return

    high = sum(item.priority_level == "High Priority" for item in items)
    medium = sum(item.priority_level == "Medium Priority" for item in items)
    low = sum(item.priority_level == "Low Priority" for item in items)
    metrics = st.columns(3)
    metrics[0].metric("High priority", high, border=True)
    metrics[1].metric("Medium priority", medium, border=True)
    metrics[2].metric("Low priority", low, border=True)

    import pandas as pd

    table = pd.DataFrame(
        [
            {
                "Rank": item.rank,
                "Test": item.name,
                "Priority": item.priority_level,
                "Score": item.priority_score,
                "Category": item.category,
                "Status": item.status,
                "Reason": item.reason,
                "Branch score": item.branch_score,
            }
            for item in items
        ]
    )
    st.dataframe(
        table,
        hide_index=True,
        alt="Generated test cases ranked by priority score",
    )

    chart_data = pd.DataFrame(
        {
            "Test": [item.name for item in items],
            "Priority score": [item.priority_score for item in items],
        }
    )
    st.bar_chart(
        chart_data,
        x="Test",
        y="Priority score",
        horizontal=True,
        alt="Test-case prioritisation scores in descending rank",
    )

    st.download_button(
        "Download prioritisation report",
        data=table.to_csv(index=False),
        file_name="test_prioritisation.csv",
        mime="text/csv",
        icon=":material/download:",
        width="stretch",
    )


def home_dashboard() -> None:
    st.title("Home dashboard", anchor=False)
    st.caption("Generative AI based automated software test case framework")

    execution = st.session_state.execution_result
    items = st.session_state.prioritized_tests
    generated_count = st.session_state.generated_test_count
    passed = execution.passed if execution is not None else 0
    failed = execution.failed if execution is not None else 0
    coverage = execution.coverage_percent if execution is not None else 0.0
    success = execution.success_rate if execution is not None else 0.0

    metrics = st.columns(5)
    metrics[0].metric("Generated tests", generated_count, border=True)
    metrics[1].metric("Passed", passed, border=True)
    metrics[2].metric("Failed", failed, border=True)
    metrics[3].metric("Coverage", f"{coverage:.2f}%", border=True)
    metrics[4].metric("Success rate", f"{success:.2f}%", border=True)

    high = sum(item.priority_level == "High Priority" for item in items)
    medium = sum(item.priority_level == "Medium Priority" for item in items)
    low = sum(item.priority_level == "Low Priority" for item in items)

    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Workflow progress")
            steps = [
                ("Source loaded", bool(st.session_state.source_code)),
                ("AST analysis complete", st.session_state.analysis_result is not None),
                ("Tests generated", bool(st.session_state.generated_tests)),
                ("Tests executed", execution is not None),
                ("Tests prioritised", bool(items)),
            ]
            for label, complete in steps:
                icon = ":material/check_circle:" if complete else ":material/radio_button_unchecked:"
                st.markdown(f"{icon} {label}")

    with right:
        with st.container(border=True):
            st.subheader("Priority distribution")
            import pandas as pd
            import plotly.express as px

            priority_data = pd.DataFrame(
                {
                    "Priority": ["High", "Medium", "Low"],
                    "Count": [high, medium, low],
                }
            )
            if items:
                fig = px.bar(
                    priority_data,
                    x="Priority",
                    y="Count",
                    color="Priority",
                    color_discrete_map={
                        "High": "#DC2626",
                        "Medium": "#D97706",
                        "Low": "#16A34A",
                    },
                )
                fig.update_layout(showlegend=False, height=260, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig, width="stretch")
            else:
                st.caption("No prioritisation data has been calculated.")


def reports_page() -> None:
    st.title("Results and reports", anchor=False)
    st.caption("Module 6 - consolidated metrics, detailed results, and downloadable reports.")

    analysis = st.session_state.analysis_result
    execution = st.session_state.execution_result
    items = st.session_state.prioritized_tests

    if analysis is None and execution is None and not items:
        st.info("No results are available yet. Upload, generate, execute, and prioritise tests first.")
        return

    report = build_report(
        st.session_state.source_filename or "source.py",
        analysis,
        execution,
        items,
        generated_count=st.session_state.generated_test_count,
    )

    summary = report["summary"]
    metrics = st.columns(7)
    metrics[0].metric("Generated", summary["total_generated"], border=True)
    metrics[1].metric("Passed", summary["passed"], border=True)
    metrics[2].metric("Failed", summary["failed"], border=True)
    metrics[3].metric("Coverage", f"{summary['coverage_percent']:.2f}%", border=True)
    metrics[4].metric("Success", f"{summary['success_rate']:.2f}%", border=True)
    metrics[5].metric("Time", f"{summary['execution_time']:.2f}s", border=True)
    metrics[6].metric("Branches", f"{summary['branch_percent']:.2f}%", border=True)

    left, right = st.columns(2)
    with left:
        with st.container(border=True):
            st.subheader("Test execution summary")
            import pandas as pd
            import plotly.graph_objects as go

            execution_data = pd.DataFrame(
                {
                    "Status": ["Passed", "Failed", "Skipped"],
                    "Count": [summary["passed"], summary["failed"], summary["skipped"]],
                }
            )
            fig = go.Figure(
                go.Pie(
                    labels=execution_data["Status"],
                    values=execution_data["Count"],
                    hole=0.55,
                    marker=dict(colors=["#16A34A", "#DC2626", "#64748B"]),
                )
            )
            fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, alt="Test execution status distribution", width="stretch")

    with right:
        with st.container(border=True):
            st.subheader("Priority summary")
            import pandas as pd
            import plotly.express as px

            priority_data = pd.DataFrame(
                {
                    "Priority": ["High", "Medium", "Low"],
                    "Count": [
                        summary["high_priority"],
                        summary["medium_priority"],
                        summary["low_priority"],
                    ],
                }
            )
            fig = px.bar(priority_data, x="Priority", y="Count", color="Priority")
            fig.update_layout(showlegend=False, height=300, margin=dict(l=10, r=10, t=10, b=10))
            st.plotly_chart(fig, alt="High, medium, and low priority test counts", width="stretch")

    if items:
        st.subheader("Prioritised test cases")
        st.dataframe(
            [
                {
                    "Rank": item.rank,
                    "Test": item.name,
                    "Score": item.priority_score,
                    "Priority": item.priority_level,
                    "Status": item.status,
                    "Reason": item.reason,
                }
                for item in items
            ],
            hide_index=True,
            alt="Final prioritised test-case report",
        )

    st.subheader("Execution history")
    history = load_history(HISTORY_DIR)
    if history:
        import pandas as pd
        import plotly.express as px

        history_df = pd.DataFrame(
            [
                {
                    "Timestamp": entry["timestamp"],
                    "Source": entry["source_filename"],
                    "Passed": entry["passed"],
                    "Failed": entry["failed"],
                    "Skipped": entry["skipped"],
                    "Success %": entry["success_rate"],
                    "Coverage %": entry["coverage_percent"],
                    "Time (s)": entry["execution_time"],
                }
                for entry in history
            ]
        )
        st.dataframe(
            history_df,
            hide_index=True,
            alt="Persistent test execution history",
        )

        trend = history_df.iloc[::-1]
        fig = px.line(
            trend,
            x="Timestamp",
            y=["Success %", "Coverage %"],
            markers=True,
            title="Recent success and coverage trend",
        )
        fig.update_layout(height=320)
        st.plotly_chart(fig, alt="Execution success and coverage trend", width="stretch")

        history_json = json.dumps(history, indent=2, ensure_ascii=False)
        history_columns = st.columns(2)
        history_columns[0].download_button(
            "Download execution history",
            data=history_json,
            file_name="execution_history.json",
            mime="application/json",
            width="stretch",
        )
        if history_columns[1].button(
            "Clear history",
            icon=":material/delete:",
            width="stretch",
        ):
            clear_history(HISTORY_DIR)
            st.success("Execution history cleared.", icon=":material/check_circle:")
            st.rerun()
    else:
        st.info("No persisted execution history is available yet.")

    json_path = save_json_report(
        report,
        PROJECT_ROOT / "reports",
        st.session_state.source_filename or "source.py",
    )
    text_path = save_text_report(
        report,
        PROJECT_ROOT / "reports",
        st.session_state.source_filename or "source.py",
    )

    st.subheader("Download reports")
    download_columns = st.columns(3)
    download_columns[0].download_button(
        "JSON report",
        data=json_path.read_text(encoding="utf-8"),
        file_name=json_path.name,
        mime="application/json",
        width="stretch",
    )
    download_columns[1].download_button(
        "CSV prioritisation",
        data=prioritisation_csv(items),
        file_name="test_prioritisation.csv",
        mime="text/csv",
        width="stretch",
    )
    download_columns[2].download_button(
        "Text summary",
        data=text_path.read_text(encoding="utf-8"),
        file_name=text_path.name,
        mime="text/plain",
        width="stretch",
    )


with st.sidebar:
    st.markdown("## AI Test Framework")
    st.caption("Generative test engineering")
    page = st.radio(
        "Navigation",
        [
            "Home Dashboard",
            "Upload Source Code",
            "Source Code Analysis",
            "Generate Test Cases",
            "Execute Test Cases",
            "Prioritise Test Cases",
            "Results and Reports",
        ],
        label_visibility="collapsed",
    )

if page == "Upload Source Code":
    upload_page()
elif page == "Home Dashboard":
    home_dashboard()
elif page == "Source Code Analysis":
    analysis_page()
elif page == "Generate Test Cases":
    generation_page()
elif page == "Execute Test Cases":
    execution_page()
elif page == "Prioritise Test Cases":
    prioritization_page()
else:
    reports_page()
