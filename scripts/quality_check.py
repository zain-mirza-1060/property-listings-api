"""CuddlyNest Python Code Quality Framework.

A comprehensive, reusable code quality framework for all Python microservices.

Features:
- Multi-tool integration (flake8, pylint, pyflakes, pycodestyle, isort, pydocstyle)
- Scoring system with letter grades (A+, A, B, C, D, F)
- Multiple report formats (Text, JSON, HTML)
- Configuration presets (microservice, library, application)
- Pre-commit hook generation
- CI/CD configuration generation (GitHub Actions, GitLab CI, Bitbucket)

Usage:
    python scripts/quality_check.py check [OPTIONS]
    python scripts/quality_check.py init --preset microservice
    python scripts/quality_check.py install-hooks
    python scripts/quality_check.py generate-ci --platform github
    python scripts/quality_check.py report --format html --output report.html
"""

import argparse
import html
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# CONFIGURATION & CONSTANTS


class LetterGrade(Enum):
    """Letter grade system for quality scores."""

    A_PLUS = ("A+", 95, 100)
    A = ("A", 90, 94)
    B_PLUS = ("B+", 85, 89)
    B = ("B", 80, 84)
    C_PLUS = ("C+", 75, 79)
    C = ("C", 70, 74)
    D = ("D", 60, 69)
    F = ("F", 0, 59)

    @classmethod
    def from_score(cls, score: float) -> "LetterGrade":
        """Get letter grade from numeric score."""
        for grade in cls:
            _, min_score, max_score = grade.value
            if min_score <= score <= max_score:
                return grade
        return cls.F


# Tool weights for scoring (must sum to 100)
DEFAULT_TOOL_WEIGHTS = {
    "flake8": 25,
    "pylint": 25,
    "isort": 15,
    "pydocstyle": 15,
    "pyflakes": 10,
    "pycodestyle": 10,
}

# Fail thresholds by preset
PRESET_THRESHOLDS = {
    "microservice": {"min_score": 70, "grade": "C"},
    "library": {"min_score": 85, "grade": "B+"},
    "application": {"min_score": 75, "grade": "C+"},
}

# Configuration presets
CONFIG_PRESETS = {
    "microservice": {
        "max_line_length": 120,
        "max_complexity": 15,
        "min_score": 70,
        "tools": ["flake8", "pylint", "isort", "pydocstyle"],
    },
    "library": {
        "max_line_length": 100,
        "max_complexity": 10,
        "min_score": 85,
        "tools": ["flake8", "pylint", "isort", "pydocstyle", "pyflakes", "pycodestyle"],
    },
    "application": {
        "max_line_length": 120,
        "max_complexity": 12,
        "min_score": 75,
        "tools": ["flake8", "pylint", "isort", "pydocstyle"],
    },
}


# DATA CLASSES

@dataclass
class ToolResult:
    """Result from a single tool execution."""

    tool: str
    passed: bool
    score: float  # 0-100
    issues_count: int
    duration: float
    output: str
    errors: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class QualityReport:
    """Complete quality report."""

    timestamp: str
    path: str
    overall_score: float
    grade: str
    passed: bool
    tool_results: List[ToolResult]
    summary: Dict[str, Any]
    config: Dict[str, Any]


# COLORS FOR TERMINAL OUTPUT

class Colors:
    """ANSI color codes."""

    HEADER = "\033[95m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"

    @classmethod
    def disable(cls):
        """Disable colors for non-TTY output."""
        for attr in [
            "HEADER",
            "BLUE",
            "CYAN",
            "GREEN",
            "YELLOW",
            "RED",
            "ENDC",
            "BOLD",
        ]:
            setattr(cls, attr, "")


# TOOL RUNNERS

class ToolRunner:
    """Base class for running quality tools."""

    def __init__(self, path: str, config: Dict[str, Any]):
        self.path = path
        self.config = config
        self.project_root = Path(__file__).parent.parent

    def _run_command(self, cmd: List[str], timeout: int = 300) -> Tuple[int, str, str]:
        """Run a command and return exit code, stdout, stderr."""
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=self.project_root,
            )
            return result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            return 1, "", f"Command timed out after {timeout}s"
        except FileNotFoundError:
            return 1, "", f"Command not found: {cmd[0]}"
        except Exception as e:
            return 1, "", str(e)

    def _count_issues(self, output: str) -> int:
        """Count issues from output."""
        lines = [ln for ln in output.strip().split("\n") if ln.strip() and ":" in ln]
        return len(lines)

    def _parse_errors(self, output: str) -> List[Dict[str, Any]]:
        """Parse errors from output into structured format."""
        errors = []
        for line in output.strip().split("\n"):
            if ":" in line and line.strip():
                parts = line.split(":", 3)
                if len(parts) >= 3:
                    errors.append(
                        {
                            "file": parts[0],
                            "line": parts[1] if len(parts) > 1 else "0",
                            "message": parts[-1].strip() if parts else line,
                        }
                    )
        return errors[:50]  # Limit to 50 errors


class Flake8Runner(ToolRunner):
    """Run flake8 (pyflakes + pycodestyle + mccabe)."""

    def run(self) -> ToolResult:
        import time

        start = time.time()

        cmd = ["python3", "-m", "flake8", "--config=.flake8", "--count", self.path]
        exit_code, stdout, stderr = self._run_command(cmd)
        duration = time.time() - start

        issues = self._count_issues(stdout)
        # Score: Start at 100, deduct 2 points per issue (min 0)
        score = max(0, 100 - (issues * 2))

        # Pass if no issues found (score == 100), not based on exit code
        return ToolResult(
            tool="flake8",
            passed=issues == 0,
            score=score,
            issues_count=issues,
            duration=duration,
            output=stdout[:2000],
            errors=self._parse_errors(stdout),
        )


class PylintRunner(ToolRunner):
    """Run pylint for comprehensive analysis."""

    def run(self) -> ToolResult:
        import time

        start = time.time()

        cmd = [
            "python3",
            "-m",
            "pylint",
            "--rcfile=pyproject.toml",
            "--output-format=text",
            "--score=yes",
            "--disable=E0401",
            self.path,
        ]
        exit_code, stdout, stderr = self._run_command(cmd)
        duration = time.time() - start

        full_output = stdout + "\n" + stderr

        score = 100.0
        for line in full_output.split("\n"):
            if "Your code has been rated at" in line or "rated at" in line:
                match = re.search(r"rated at ([\-\d.]+)/10", line)
                if match:
                    raw_score = float(match.group(1))
                    score = max(0, raw_score * 10)

        # Count actual issue lines
        issues = 0
        for line in stdout.split("\n"):
            if re.match(r"^.+:\d+:\d+: [A-Z]\d{4}:", line.strip()):
                issues += 1

        # If no score found but no issues, assume pass
        if score == 100.0 and issues > 0:
            score = max(0, 100 - (issues * 2))

        return ToolResult(
            tool="pylint",
            passed=score >= 70,
            score=score,
            issues_count=issues,
            duration=duration,
            output=stdout[:2000],
            errors=self._parse_errors(stdout),
        )


class IsortRunner(ToolRunner):
    """Run isort for import sorting."""

    def run(self) -> ToolResult:
        import time

        start = time.time()

        cmd = [
            "python3",
            "-m",
            "isort",
            "--check-only",
            "--diff",
            "--profile=black",
            "--line-length=120",
            self.path,
        ]
        exit_code, stdout, stderr = self._run_command(cmd)
        duration = time.time() - start

        # Count files that need fixing
        issues = stdout.count("would be reformatted") + stdout.count("ERROR")
        score = 100 if exit_code == 0 else max(0, 100 - (issues * 10))

        return ToolResult(
            tool="isort",
            passed=exit_code == 0,
            score=score,
            issues_count=issues,
            duration=duration,
            output=stdout[:2000],
            errors=[],
        )


class PydocstyleRunner(ToolRunner):
    """Run pydocstyle for docstring checking."""

    def run(self) -> ToolResult:
        import time

        start = time.time()

        # Relaxed ignores for microservices - skip class/method/function docstrings
        # D403: First word capitalization
        cmd = [
            "python3",
            "-m",
            "pydocstyle",
            "--convention=google",
            "--add-ignore=D100,D101,D102,D103,D104,D105,D106,D107,D203,D213,D403",
            self.path,
        ]
        exit_code, stdout, stderr = self._run_command(cmd)
        duration = time.time() - start

        issues = self._count_issues(stdout)
        # Score: 100 if no issues, deduct 5 per issue
        score = max(0, 100 - (issues * 5))

        return ToolResult(
            tool="pydocstyle",
            passed=issues == 0,
            score=score,
            issues_count=issues,
            duration=duration,
            output=stdout[:2000],
            errors=self._parse_errors(stdout),
        )


class PyflakesRunner(ToolRunner):
    """Run pyflakes for unused imports/variables detection."""

    def run(self) -> ToolResult:
        import time

        start = time.time()

        cmd = ["python3", "-m", "pyflakes", self.path]
        exit_code, stdout, stderr = self._run_command(cmd)
        duration = time.time() - start

        issues = self._count_issues(stdout)
        score = max(0, 100 - (issues * 5))

        return ToolResult(
            tool="pyflakes",
            passed=exit_code == 0,
            score=score,
            issues_count=issues,
            duration=duration,
            output=stdout[:2000],
            errors=self._parse_errors(stdout),
        )


class PycodestyleRunner(ToolRunner):
    """Run pycodestyle for PEP8 checking."""

    def run(self) -> ToolResult:
        import time

        start = time.time()

        cmd = [
            "python3",
            "-m",
            "pycodestyle",
            "--max-line-length=120",
            "--ignore=E501,W503,W504,E203",
            self.path,
        ]
        exit_code, stdout, stderr = self._run_command(cmd)
        duration = time.time() - start

        issues = self._count_issues(stdout)
        score = max(0, 100 - (issues * 2))

        return ToolResult(
            tool="pycodestyle",
            passed=exit_code == 0,
            score=score,
            issues_count=issues,
            duration=duration,
            output=stdout[:2000],
            errors=self._parse_errors(stdout),
        )

# QUALITY CHECKER


class QualityChecker:
    """Main quality checker that orchestrates all tools."""

    def __init__(self, path: str = "app/", config: Optional[Dict] = None):
        self.path = path
        self.config = config or CONFIG_PRESETS["microservice"]
        self.project_root = Path(__file__).parent.parent
        self.results: List[ToolResult] = []

        # Tool registry
        self.tools = {
            "flake8": Flake8Runner,
            "pylint": PylintRunner,
            "isort": IsortRunner,
            "pydocstyle": PydocstyleRunner,
            "pyflakes": PyflakesRunner,
            "pycodestyle": PycodestyleRunner,
        }

    def run_all(self, tools: Optional[List[str]] = None) -> QualityReport:
        """Run all quality checks and return report."""
        tools_to_run = tools or self.config.get("tools", list(self.tools.keys()))

        self.results = []
        for tool_name in tools_to_run:
            if tool_name in self.tools:
                runner = self.tools[tool_name](self.path, self.config)
                result = runner.run()
                self.results.append(result)

        return self._build_report()

    def _calculate_overall_score(self) -> float:
        """Calculate weighted overall score."""
        if not self.results:
            return 0.0

        total_weight = 0
        weighted_score = 0

        for result in self.results:
            weight = DEFAULT_TOOL_WEIGHTS.get(result.tool, 10)
            weighted_score += result.score * weight
            total_weight += weight

        return round(weighted_score / total_weight, 2) if total_weight > 0 else 0.0

    def _build_report(self) -> QualityReport:
        """Build complete quality report."""
        overall_score = self._calculate_overall_score()
        grade = LetterGrade.from_score(overall_score)
        min_score = self.config.get("min_score", 70)

        total_issues = sum(r.issues_count for r in self.results)
        total_duration = sum(r.duration for r in self.results)
        passed_tools = sum(1 for r in self.results if r.passed)

        return QualityReport(
            timestamp=datetime.now().isoformat(),
            path=self.path,
            overall_score=overall_score,
            grade=grade.value[0],
            passed=overall_score >= min_score,
            tool_results=self.results,
            summary={
                "total_issues": total_issues,
                "total_duration": round(total_duration, 2),
                "tools_run": len(self.results),
                "tools_passed": passed_tools,
                "tools_failed": len(self.results) - passed_tools,
            },
            config=self.config,
        )

# REPORT GENERATORS


class ReportGenerator:
    """Generate reports in various formats."""

    @staticmethod
    def to_text(report: QualityReport, verbose: bool = False) -> str:
        """Generate text report for console."""
        lines = []

        # Header
        lines.append(f"\n{'='*70}")
        lines.append(f"{'CuddlyNest Python Code Quality Report':^70}")
        lines.append(f"{'='*70}\n")

        # Summary
        grade_color = Colors.GREEN if report.passed else Colors.RED
        lines.append(f"  Path:           {report.path}")
        lines.append(f"  Timestamp:      {report.timestamp}")
        lines.append(
            f"  Overall Score:  {grade_color}{report.overall_score}/100{Colors.ENDC}"
        )
        lines.append(f"  Grade:          {grade_color}{report.grade}{Colors.ENDC}")
        lines.append(
            f"  Status:         {grade_color}{'PASSED' if report.passed else 'FAILED'}{Colors.ENDC}"
        )
        lines.append(f"  Min Required:   {report.config.get('min_score', 70)}")
        lines.append("")

        # Tool Results
        lines.append(
            f"  {'Tool':<15} {'Score':>8} {'Issues':>8} {'Time':>8} {'Status':>10}"
        )
        lines.append(f"  {'-'*15} {'-'*8} {'-'*8} {'-'*8} {'-'*10}")

        for result in report.tool_results:
            status_color = Colors.GREEN if result.passed else Colors.RED
            status = "✓ Pass" if result.passed else "✗ Fail"
            lines.append(
                f"  {result.tool:<15} {result.score:>7.1f} {result.issues_count:>8} "
                f"{result.duration:>7.2f}s {status_color}{status:>10}{Colors.ENDC}"
            )

        lines.append("")

        # Summary stats
        lines.append(f"  Total Issues:   {report.summary['total_issues']}")
        lines.append(f"  Total Time:     {report.summary['total_duration']}s")
        lines.append(
            f"  Tools Passed:   {report.summary['tools_passed']}/{report.summary['tools_run']}"
        )

        # Verbose output
        if verbose:
            lines.append(f"\n{'='*70}")
            lines.append("Detailed Issues:")
            lines.append(f"{'='*70}\n")
            for result in report.tool_results:
                if result.errors:
                    lines.append(f"\n  [{result.tool}] ({result.issues_count} issues):")
                    for error in result.errors[:10]:
                        lines.append(
                            f"    {error.get('file', '')}:{error.get('line', '')} - {error.get('message', '')}"
                        )

        lines.append(f"\n{'='*70}\n")

        return "\n".join(lines)

    @staticmethod
    def to_json(report: QualityReport) -> str:
        """Generate JSON report."""
        data = {
            "timestamp": report.timestamp,
            "path": report.path,
            "overall_score": report.overall_score,
            "grade": report.grade,
            "passed": report.passed,
            "summary": report.summary,
            "config": report.config,
            "tools": [
                {
                    "name": r.tool,
                    "score": r.score,
                    "passed": r.passed,
                    "issues_count": r.issues_count,
                    "duration": r.duration,
                    "errors": r.errors,
                }
                for r in report.tool_results
            ],
        }
        return json.dumps(data, indent=2)

    @staticmethod
    def to_html(report: QualityReport) -> str:
        """Generate HTML report with interactive dashboard."""
        grade_color = "#28a745" if report.passed else "#dc3545"

        tool_rows = ""
        for r in report.tool_results:
            status_color = "#28a745" if r.passed else "#dc3545"
            status = "✓ Pass" if r.passed else "✗ Fail"
            tool_rows += f"""
            <tr>
                <td>{html.escape(r.tool)}</td>
                <td>{r.score:.1f}</td>
                <td>{r.issues_count}</td>
                <td>{r.duration:.2f}s</td>
                <td style="color: {status_color}">{status}</td>
            </tr>
            """

        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Code Quality Report</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: #1a1a2e; color: #eee; padding: 20px; }}
        .container {{ max-width: 1000px; margin: 0 auto; }}
        .header {{ text-align: center; padding: 30px; background: #16213e; border-radius: 10px; margin-bottom: 20px; }}
        .header h1 {{ color: #e94560; margin-bottom: 10px; }}
        .score-card {{ display: flex; justify-content: space-around; flex-wrap: wrap; gap: 20px; margin-bottom: 20px; }}
        .score-item {{ background: #16213e; padding: 20px; border-radius: 10px; text-align: center; min-width: 150px; }}
        .score-item .value {{ font-size: 2em; font-weight: bold; color: {grade_color}; }}
        .score-item .label {{ color: #888; margin-top: 5px; }}
        table {{ width: 100%; border-collapse: collapse; background: #16213e; border-radius: 10px; overflow: hidden; }}
        th, td {{ padding: 15px; text-align: left; border-bottom: 1px solid #0f3460; }}
        th {{ background: #0f3460; color: #e94560; }}
        tr:hover {{ background: #0f3460; }}
        .footer {{ text-align: center; padding: 20px; color: #666; margin-top: 20px; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🐍 Code Quality Report</h1>
            <p>CuddlyNest Python Code Quality Framework</p>
            <p style="color: #888;">{html.escape(report.timestamp)}</p>
        </div>

        <div class="score-card">
            <div class="score-item">
                <div class="value">{report.overall_score}</div>
                <div class="label">Overall Score</div>
            </div>
            <div class="score-item">
                <div class="value">{report.grade}</div>
                <div class="label">Grade</div>
            </div>
            <div class="score-item">
                <div class="value" style="color: {grade_color}">{'PASSED' if report.passed else 'FAILED'}</div>
                <div class="label">Status</div>
            </div>
            <div class="score-item">
                <div class="value">{report.summary['total_issues']}</div>
                <div class="label">Total Issues</div>
            </div>
        </div>

        <table>
            <thead>
                <tr>
                    <th>Tool</th>
                    <th>Score</th>
                    <th>Issues</th>
                    <th>Duration</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                {tool_rows}
            </tbody>
        </table>

        <div class="footer">
            <p>Generated by CuddlyNest Python Code Quality Framework</p>
            <p>Path: {html.escape(report.path)} | Duration: {report.summary['total_duration']}s</p>
        </div>
    </div>
</body>
</html>
        """


# CI/CD GENERATORS

class CIGenerator:
    """Generate CI/CD configuration files."""

    @staticmethod
    def github_actions() -> str:
        """Generate GitHub Actions workflow."""
        return """# GitHub Actions - Code Quality Workflow
# Generated by CuddlyNest Python Code Quality Framework

name: Code Quality

on:
  push:
    branches: [main, master, develop]
  pull_request:
    branches: [main, master, develop]

jobs:
  quality:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: 'pip'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run Quality Checks
        run: python scripts/quality_check.py check --ci --min-score 70

      - name: Upload Quality Report
        uses: actions/upload-artifact@v4
        if: always()
        with:
          name: quality-report
          path: quality-report.html
"""

    @staticmethod
    def gitlab_ci() -> str:
        """Generate GitLab CI configuration."""
        return """# GitLab CI - Code Quality
# Generated by CuddlyNest Python Code Quality Framework

stages:
  - quality
  - test
  - deploy

quality:
  stage: quality
  image: python:3.11-slim
  script:
    - pip install -r requirements.txt
    - python scripts/quality_check.py check --ci --min-score 70
  artifacts:
    paths:
      - quality-report.html
    expire_in: 1 week
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
"""

    @staticmethod
    def bitbucket_pipelines() -> str:
        """Generate Bitbucket Pipelines configuration."""
        return """# Bitbucket Pipelines - Code Quality
# Generated by CuddlyNest Python Code Quality Framework

image: python:3.11-slim

pipelines:
  default:
    - step:
        name: Code Quality
        caches:
          - pip
        script:
          - pip install -r requirements.txt
          - python scripts/quality_check.py check --ci --min-score 70
        artifacts:
          - quality-report.html

  pull-requests:
    '**':
      - step:
          name: PR Quality Check
          script:
            - pip install -r requirements.txt
            - python scripts/quality_check.py check --ci --min-score 70
"""

    @staticmethod
    def pre_commit_config() -> str:
        """Generate pre-commit configuration."""
        return """# Pre-commit Configuration
# Generated by CuddlyNest Python Code Quality Framework
# Install: pre-commit install

repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-merge-conflict

  - repo: https://github.com/pycqa/isort
    rev: 5.13.2
    hooks:
      - id: isort
        args: ['--profile', 'black', '--line-length', '120']

  - repo: https://github.com/pycqa/flake8
    rev: 7.0.0
    hooks:
      - id: flake8
        args: ['--config=.flake8']

  - repo: https://github.com/pylint-dev/pylint
    rev: v3.0.3
    hooks:
      - id: pylint
        args: ['--rcfile=pyproject.toml', '--fail-under=7.0']
        files: ^app/

  - repo: https://github.com/pycqa/pydocstyle
    rev: 6.3.0
    hooks:
      - id: pydocstyle
        args: ['--convention=google', '--add-ignore=D100,D104,D107,D203,D213']
        exclude: ^tests/
"""


# CLI COMMANDS


def cmd_check(args):
    """Run quality checks."""
    if args.ci or not sys.stdout.isatty():
        Colors.disable()

    config = CONFIG_PRESETS.get(args.preset, CONFIG_PRESETS["microservice"])
    if args.min_score:
        config["min_score"] = args.min_score

    print(
        f"\n{Colors.CYAN}{Colors.BOLD}🔍 Running Code Quality Checks...{Colors.ENDC}\n"
    )

    checker = QualityChecker(path=args.path, config=config)
    tools = args.tools.split(",") if args.tools else None
    report = checker.run_all(tools=tools)

    # Print text report
    print(ReportGenerator.to_text(report, verbose=args.verbose))

    # Save reports if requested
    if args.output:
        if args.format == "json":
            with open(args.output, "w") as f:
                f.write(ReportGenerator.to_json(report))
        elif args.format == "html":
            with open(args.output, "w") as f:
                f.write(ReportGenerator.to_html(report))
        print(f"Report saved to: {args.output}")

    # CI mode always saves HTML report
    if args.ci:
        with open("quality-report.html", "w") as f:
            f.write(ReportGenerator.to_html(report))

    # Exit with appropriate code
    sys.exit(0 if report.passed else 1)


def cmd_init(args):
    """Initialize project configuration."""
    preset = args.preset
    config = CONFIG_PRESETS.get(preset, CONFIG_PRESETS["microservice"])

    print(
        f"\n{Colors.CYAN}Initializing project with '{preset}' preset...{Colors.ENDC}\n"
    )
    print(f"  Max line length: {config['max_line_length']}")
    print(f"  Max complexity:  {config['max_complexity']}")
    print(f"  Min score:       {config['min_score']}")
    print(f"  Tools:           {', '.join(config['tools'])}")
    print(f"\n{Colors.GREEN}✓ Configuration preset '{preset}' ready!{Colors.ENDC}")
    print(
        f"\nRun quality checks with: python scripts/quality_check.py check --preset {preset}\n"
    )


def cmd_install_hooks(args):
    """Install pre-commit hooks."""
    print(f"\n{Colors.CYAN}Installing pre-commit hooks...{Colors.ENDC}\n")

    # Check if pre-commit is installed
    result = subprocess.run(["pre-commit", "--version"], capture_output=True)
    if result.returncode != 0:
        print(f"{Colors.YELLOW}Installing pre-commit...{Colors.ENDC}")
        subprocess.run([sys.executable, "-m", "pip", "install", "pre-commit"])

    # Install hooks
    subprocess.run(["pre-commit", "install"])
    subprocess.run(["pre-commit", "install", "--hook-type", "commit-msg"])

    print(f"\n{Colors.GREEN}✓ Pre-commit hooks installed!{Colors.ENDC}")
    print("\nHooks will run automatically before each commit.")
    print("Run manually with: pre-commit run --all-files\n")


def cmd_generate_ci(args):
    """Generate CI configuration."""
    generators = {
        "github": (
            "GitHub Actions",
            ".github/workflows/quality.yml",
            CIGenerator.github_actions,
        ),
        "gitlab": ("GitLab CI", ".gitlab-ci.yml", CIGenerator.gitlab_ci),
        "bitbucket": (
            "Bitbucket Pipelines",
            "bitbucket-pipelines.yml",
            CIGenerator.bitbucket_pipelines,
        ),
    }

    if args.platform not in generators:
        print(f"Unknown platform: {args.platform}")
        print(f"Available: {', '.join(generators.keys())}")
        sys.exit(1)
    name, filename, generator = generators[args.platform]
    content = generator()

    if args.output:
        filename = args.output

    # Create directory if needed
    Path(filename).parent.mkdir(parents=True, exist_ok=True)

    with open(filename, "w") as f:
        f.write(content)

    print(
        f"\n{Colors.GREEN}✓ Generated {name} configuration: {filename}{Colors.ENDC}\n"
    )


def cmd_report(args):
    """Generate a report from existing data or run new check."""
    config = CONFIG_PRESETS.get(args.preset, CONFIG_PRESETS["microservice"])

    checker = QualityChecker(path=args.path, config=config)
    report = checker.run_all()

    if args.format == "json":
        output = ReportGenerator.to_json(report)
    elif args.format == "html":
        output = ReportGenerator.to_html(report)
    else:
        output = ReportGenerator.to_text(report)

    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"Report saved to: {args.output}")
    else:
        print(output)


# MAIN


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="CuddlyNest Python Code Quality Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Check command
    check_parser = subparsers.add_parser("check", help="Run quality checks")
    check_parser.add_argument("--path", default="app/", help="Path to check")
    check_parser.add_argument(
        "--preset",
        choices=["microservice", "library", "application"],
        default="microservice",
        help="Configuration preset",
    )
    check_parser.add_argument("--min-score", type=int, help="Minimum passing score")
    check_parser.add_argument("--tools", help="Comma-separated list of tools to run")
    check_parser.add_argument(
        "--format", choices=["text", "json", "html"], default="text"
    )
    check_parser.add_argument("--output", help="Output file path")
    check_parser.add_argument(
        "--verbose", "-v", action="store_true", help="Verbose output"
    )
    check_parser.add_argument("--ci", action="store_true", help="CI mode")
    check_parser.set_defaults(func=cmd_check)

    # Init command
    init_parser = subparsers.add_parser("init", help="Initialize project configuration")
    init_parser.add_argument(
        "--preset",
        choices=["microservice", "library", "application"],
        default="microservice",
        help="Configuration preset",
    )
    init_parser.set_defaults(func=cmd_init)

    # Install hooks command
    hooks_parser = subparsers.add_parser(
        "install-hooks", help="Install pre-commit hooks"
    )
    hooks_parser.set_defaults(func=cmd_install_hooks)

    # Generate CI command
    ci_parser = subparsers.add_parser("generate-ci", help="Generate CI configuration")
    ci_parser.add_argument(
        "--platform",
        choices=["github", "gitlab", "bitbucket"],
        required=True,
        help="CI platform",
    )
    ci_parser.add_argument("--output", help="Output file path")
    ci_parser.set_defaults(func=cmd_generate_ci)

    # Report command
    report_parser = subparsers.add_parser("report", help="Generate quality report")
    report_parser.add_argument("--path", default="app/", help="Path to check")
    report_parser.add_argument(
        "--preset", default="microservice", help="Configuration preset"
    )
    report_parser.add_argument(
        "--format", choices=["text", "json", "html"], default="text"
    )
    report_parser.add_argument("--output", help="Output file path")
    report_parser.set_defaults(func=cmd_report)

    args = parser.parse_args()

    if not args.command:
        # Default to check command
        args.command = "check"
        args.path = "app/"
        args.preset = "microservice"
        args.min_score = None
        args.tools = None
        args.format = "text"
        args.output = None
        args.verbose = False
        args.ci = False
        args.func = cmd_check

    args.func(args)


if __name__ == "__main__":
    main()
