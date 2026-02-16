#!/usr/bin/env python3
"""
Test Runner Script for Resume Matcher

This script provides automated test execution with various options and reporting.
It serves as the main entry point for running tests in different configurations.
"""

import os
import sys
import subprocess
import argparse
import json
import time
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.utils.logger import get_logger, StatusReporter

logger = get_logger(__name__, "tests")
status = StatusReporter(__name__, "tests")


class TestRunner:
    """Main test runner class for executing and managing tests."""

    def __init__(self):
        self.project_root = Path(__file__).parent
        self.test_dir = self.project_root / "tests"
        self.reports_dir = self.project_root / "test_reports"
        self.coverage_dir = self.project_root / "htmlcov"

        # Ensure directories exist
        self.reports_dir.mkdir(exist_ok=True)
        self.coverage_dir.mkdir(exist_ok=True)

    def run_unit_tests(self, verbose: bool = False, coverage: bool = True) -> bool:
        """Run unit tests."""
        status.info("Running unit tests...")

        cmd = ["python", "-m", "pytest", "tests/unit/"]

        if verbose:
            cmd.extend(["-v", "-s"])

        if coverage:
            cmd.extend([
                "--cov=src",
                "--cov-report=html",
                "--cov-report=term-missing"
            ])

        cmd.extend([
            "--junitxml=test_reports/unit_tests.xml",
            "--html=test_reports/unit_tests.html",
            "--self-contained-html"
        ])

        return self._execute_pytest(cmd, "Unit Tests")

    def run_integration_tests(self, verbose: bool = False) -> bool:
        """Run integration tests."""
        status.info("Running integration tests...")

        cmd = [
            "python", "-m", "pytest", "tests/integration/",
            "-m", "integration",
            "--junitxml=test_reports/integration_tests.xml",
            "--html=test_reports/integration_tests.html",
            "--self-contained-html"
        ]

        if verbose:
            cmd.extend(["-v", "-s"])

        return self._execute_pytest(cmd, "Integration Tests")

    def run_functional_tests(self, verbose: bool = False) -> bool:
        """Run functional tests."""
        status.info("Running functional tests...")

        cmd = [
            "python", "-m", "pytest", "tests/functional/",
            "-m", "functional",
            "--junitxml=test_reports/functional_tests.xml",
            "--html=test_reports/functional_tests.html",
            "--self-contained-html"
        ]

        if verbose:
            cmd.extend(["-v", "-s"])

        return self._execute_pytest(cmd, "Functional Tests")

    def run_performance_tests(self, verbose: bool = False) -> bool:
        """Run performance tests."""
        status.info("Running performance tests...")

        cmd = [
            "python", "-m", "pytest",
            "-m", "performance",
            "--junitxml=test_reports/performance_tests.xml",
            "--html=test_reports/performance_tests.html",
            "--self-contained-html"
        ]

        if verbose:
            cmd.extend(["-v", "-s"])

        return self._execute_pytest(cmd, "Performance Tests")

    def run_smoke_tests(self, verbose: bool = False) -> bool:
        """Run quick smoke tests."""
        status.info("Running smoke tests...")

        cmd = [
            "python", "-m", "pytest",
            "-m", "smoke",
            "--junitxml=test_reports/smoke_tests.xml",
            "--html=test_reports/smoke_tests.html",
            "--self-contained-html",
            "--maxfail=1"  # Stop on first failure for smoke tests
        ]

        if verbose:
            cmd.extend(["-v", "-s"])

        return self._execute_pytest(cmd, "Smoke Tests")

    def run_all_tests(self, verbose: bool = False, parallel: bool = False) -> bool:
        """Run all tests in sequence or parallel."""
        status.info("Running comprehensive test suite...")

        cmd = ["python", "-m", "pytest"]

        if parallel:
            cmd.extend(["-n", "auto"])  # Requires pytest-xdist
            status.info("Running tests in parallel mode")

        if verbose:
            cmd.extend(["-v", "-s"])

        cmd.extend([
            "--cov=src",
            "--cov-report=html",
            "--cov-report=xml",
            "--cov-report=term-missing",
            "--junitxml=test_reports/all_tests.xml",
            "--html=test_reports/all_tests.html",
            "--self-contained-html"
        ])

        return self._execute_pytest(cmd, "All Tests")

    def run_specific_test(self, test_path: str, verbose: bool = False) -> bool:
        """Run a specific test file or test function."""
        status.info(f"Running specific test: {test_path}")

        cmd = [
            "python", "-m", "pytest", test_path,
            "--junitxml=test_reports/specific_test.xml",
            "--html=test_reports/specific_test.html",
            "--self-contained-html"
        ]

        if verbose:
            cmd.extend(["-v", "-s"])

        return self._execute_pytest(cmd, f"Test: {test_path}")

    def run_by_marker(self, marker: str, verbose: bool = False) -> bool:
        """Run tests by marker."""
        status.info(f"Running tests marked with: {marker}")

        cmd = [
            "python", "-m", "pytest",
            "-m", marker,
            f"--junitxml=test_reports/{marker}_tests.xml",
            f"--html=test_reports/{marker}_tests.html",
            "--self-contained-html"
        ]

        if verbose:
            cmd.extend(["-v", "-s"])

        return self._execute_pytest(cmd, f"Tests marked: {marker}")

    def _execute_pytest(self, cmd: List[str], test_type: str) -> bool:
        """Execute pytest command and handle results."""
        start_time = time.time()

        try:
            # Set environment variables
            env = os.environ.copy()
            env["PYTHONPATH"] = str(self.project_root)

            # Execute command
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                env=env,
                capture_output=True,
                text=True,
                timeout=1800  # 30 minutes timeout
            )

            end_time = time.time()
            duration = end_time - start_time

            if result.returncode == 0:
                status.success(f"{test_type} completed successfully in {duration:.2f}s")
                return True
            else:
                status.error(f"{test_type} failed with return code {result.returncode}")
                if result.stdout:
                    logger.error(f"STDOUT:\n{result.stdout}")
                if result.stderr:
                    logger.error(f"STDERR:\n{result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            status.error(f"{test_type} timed out after 30 minutes")
            return False
        except Exception as e:
            status.error(f"{test_type} failed with exception: {str(e)}")
            return False

    def generate_test_report(self) -> Dict:
        """Generate comprehensive test report."""
        status.info("Generating test report...")

        report = {
            "timestamp": datetime.now().isoformat(),
            "project": "Resume Matcher",
            "test_results": {},
            "coverage": {},
            "summary": {}
        }

        # Collect test results from XML files
        xml_files = list(self.reports_dir.glob("*.xml"))
        for xml_file in xml_files:
            test_name = xml_file.stem
            # Parse XML and extract results (simplified)
            report["test_results"][test_name] = {
                "file": str(xml_file),
                "exists": xml_file.exists()
            }

        # Check coverage report
        coverage_file = self.project_root / "coverage.xml"
        if coverage_file.exists():
            report["coverage"]["file"] = str(coverage_file)
            report["coverage"]["html_report"] = str(self.coverage_dir / "index.html")

        # Summary statistics
        report["summary"] = {
            "total_test_files": len(list(self.test_dir.rglob("test_*.py"))),
            "reports_generated": len(xml_files),
            "coverage_available": coverage_file.exists()
        }

        # Save report
        report_file = self.reports_dir / "test_summary.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)

        status.success(f"Test report saved to {report_file}")
        return report

    def clean_reports(self) -> None:
        """Clean old test reports and coverage data."""
        status.info("Cleaning old test reports...")

        # Remove old reports
        for report_file in self.reports_dir.glob("*"):
            if report_file.is_file():
                report_file.unlink()

        # Remove old coverage data
        coverage_files = [
            self.project_root / "coverage.xml",
            self.project_root / ".coverage"
        ]

        for coverage_file in coverage_files:
            if coverage_file.exists():
                coverage_file.unlink()

        # Remove coverage HTML directory
        if self.coverage_dir.exists():
            import shutil
            shutil.rmtree(self.coverage_dir)
            self.coverage_dir.mkdir()

        status.success("Test reports cleaned")

    def check_dependencies(self) -> bool:
        """Check if all required testing dependencies are installed."""
        status.info("Checking test dependencies...")

        required_packages = [
            "pytest", "pytest-cov", "pytest-html", "pytest-mock",
            "pytest-asyncio", "pytest-xdist", "coverage"
        ]

        missing_packages = []

        for package in required_packages:
            try:
                subprocess.run(
                    [sys.executable, "-m", package, "--version"],
                    capture_output=True,
                    check=True
                )
            except (subprocess.CalledProcessError, FileNotFoundError):
                missing_packages.append(package)

        if missing_packages:
            status.error(f"Missing required packages: {', '.join(missing_packages)}")
            status.info("Install missing packages with: pip install " + " ".join(missing_packages))
            return False

        status.success("All test dependencies are installed")
        return True

    def list_tests(self) -> Dict:
        """List all available tests by category."""
        status.info("Collecting test information...")

        test_info = {
            "unit_tests": [],
            "integration_tests": [],
            "functional_tests": [],
            "performance_tests": []
        }

        # Collect unit tests
        unit_test_dir = self.test_dir / "unit"
        if unit_test_dir.exists():
            test_info["unit_tests"] = [
                str(f.relative_to(self.project_root))
                for f in unit_test_dir.glob("test_*.py")
            ]

        # Collect integration tests
        integration_test_dir = self.test_dir / "integration"
        if integration_test_dir.exists():
            test_info["integration_tests"] = [
                str(f.relative_to(self.project_root))
                for f in integration_test_dir.glob("test_*.py")
            ]

        # Collect functional tests
        functional_test_dir = self.test_dir / "functional"
        if functional_test_dir.exists():
            test_info["functional_tests"] = [
                str(f.relative_to(self.project_root))
                for f in functional_test_dir.glob("test_*.py")
            ]

        # Find performance tests (marked with @pytest.mark.performance)
        all_test_files = list(self.test_dir.rglob("test_*.py"))
        performance_tests = []

        for test_file in all_test_files:
            try:
                with open(test_file, 'r') as f:
                    content = f.read()
                    if "@pytest.mark.performance" in content:
                        performance_tests.append(str(test_file.relative_to(self.project_root)))
            except Exception:
                pass  # Skip files that can't be read

        test_info["performance_tests"] = performance_tests

        return test_info


def main():
    """Main entry point for test runner."""
    parser = argparse.ArgumentParser(description="Resume Matcher Test Runner")

    # Test type selection
    test_group = parser.add_mutually_exclusive_group()
    test_group.add_argument("--unit", action="store_true", help="Run unit tests")
    test_group.add_argument("--integration", action="store_true", help="Run integration tests")
    test_group.add_argument("--functional", action="store_true", help="Run functional tests")
    test_group.add_argument("--performance", action="store_true", help="Run performance tests")
    test_group.add_argument("--smoke", action="store_true", help="Run smoke tests")
    test_group.add_argument("--all", action="store_true", help="Run all tests")
    test_group.add_argument("--marker", type=str, help="Run tests by marker")
    test_group.add_argument("--test", type=str, help="Run specific test file or function")

    # Options
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument("--parallel", "-p", action="store_true", help="Run tests in parallel")
    parser.add_argument("--no-coverage", action="store_true", help="Disable coverage reporting")
    parser.add_argument("--clean", action="store_true", help="Clean old reports before running")
    parser.add_argument("--check-deps", action="store_true", help="Check test dependencies")
    parser.add_argument("--list-tests", action="store_true", help="List all available tests")
    parser.add_argument("--report", action="store_true", help="Generate test report only")

    args = parser.parse_args()

    # Create test runner
    runner = TestRunner()

    # Handle special commands
    if args.check_deps:
        success = runner.check_dependencies()
        sys.exit(0 if success else 1)

    if args.list_tests:
        test_info = runner.list_tests()
        print(json.dumps(test_info, indent=2))
        sys.exit(0)

    if args.report:
        runner.generate_test_report()
        sys.exit(0)

    if args.clean:
        runner.clean_reports()

    # Default to all tests if no specific test type selected
    if not any([args.unit, args.integration, args.functional, args.performance,
               args.smoke, args.all, args.marker, args.test]):
        args.all = True

    # Run tests
    success = False
    coverage = not args.no_coverage

    try:
        if args.unit:
            success = runner.run_unit_tests(args.verbose, coverage)
        elif args.integration:
            success = runner.run_integration_tests(args.verbose)
        elif args.functional:
            success = runner.run_functional_tests(args.verbose)
        elif args.performance:
            success = runner.run_performance_tests(args.verbose)
        elif args.smoke:
            success = runner.run_smoke_tests(args.verbose)
        elif args.marker:
            success = runner.run_by_marker(args.marker, args.verbose)
        elif args.test:
            success = runner.run_specific_test(args.test, args.verbose)
        elif args.all:
            success = runner.run_all_tests(args.verbose, args.parallel)

        # Generate report
        runner.generate_test_report()

    except KeyboardInterrupt:
        status.warning("Test execution interrupted by user")
        sys.exit(1)
    except Exception as e:
        status.error(f"Test execution failed: {str(e)}")
        sys.exit(1)

    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()