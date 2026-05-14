"""
Test Framework Module - Automated testing for smart contracts
Supports unit tests, integration tests, and fuzzing
"""

import asyncio
import json
import time
import traceback
from typing import Optional, Dict, Any, List, Callable, Union, TypeVar, Generic
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import logging
import inspect
from datetime import datetime

logger = logging.getLogger(__name__)


class TestStatus(Enum):
    """Test execution status"""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"
    ERROR = "error"


class TestType(Enum):
    """Types of tests"""
    UNIT = "unit"
    INTEGRATION = "integration"
    FUZZ = "fuzz"
    INVARIANT = "invariant"
    GAS = "gas"
    SECURITY = "security"


@dataclass
class TestResult:
    """Result of a single test"""
    name: str
    status: TestStatus
    duration: float
    message: str = ""
    error: Optional[str] = None
    gas_used: int = 0
    logs: List[str] = field(default_factory=list)
    assertions: int = 0
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "status": self.status.value,
            "duration": self.duration,
            "message": self.message,
            "error": self.error,
            "gas_used": self.gas_used,
            "logs": self.logs,
            "assertions": self.assertions,
            "timestamp": self.timestamp
        }


@dataclass
class TestCase:
    """Individual test case"""
    name: str
    test_type: TestType = TestType.UNIT
    description: str = ""
    setup: Optional[Callable] = None
    teardown: Optional[Callable] = None
    test_func: Optional[Callable] = None
    skip: bool = False
    skip_reason: str = ""
    timeout: int = 60
    tags: List[str] = field(default_factory=list)
    params: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.name and self.test_func:
            self.name = self.test_func.__name__


@dataclass
class TestSuite:
    """Collection of test cases"""
    name: str
    description: str = ""
    test_cases: List[TestCase] = field(default_factory=list)
    setup_all: Optional[Callable] = None
    teardown_all: Optional[Callable] = None
    parallel: bool = False
    
    def add_test(self, test_case: TestCase) -> None:
        self.test_cases.append(test_case)
    
    def add_test_func(self, func: Callable, **kwargs) -> None:
        test_case = TestCase(
            name=func.__name__,
            test_func=func,
            **kwargs
        )
        self.test_cases.append(test_case)
    
    def filter_by_tag(self, tag: str) -> List[TestCase]:
        return [tc for tc in self.test_cases if tag in tc.tags]
    
    def filter_by_type(self, test_type: TestType) -> List[TestCase]:
        return [tc for tc in self.test_cases if tc.test_type == test_type]


@dataclass
class TestReport:
    """Complete test execution report"""
    suite_name: str
    total_tests: int
    passed: int
    failed: int
    skipped: int
    errors: int
    duration: float
    results: List[TestResult] = field(default_factory=list)
    coverage: Optional[float] = None
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    @property
    def success_rate(self) -> float:
        if self.total_tests == 0:
            return 0.0
        return (self.passed / self.total_tests) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "suite_name": self.suite_name,
            "total_tests": self.total_tests,
            "passed": self.passed,
            "failed": self.failed,
            "skipped": self.skipped,
            "errors": self.errors,
            "duration": self.duration,
            "success_rate": self.success_rate,
            "coverage": self.coverage,
            "timestamp": self.timestamp,
            "results": [r.to_dict() for r in self.results]
        }
    
    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


class Assertion:
    """Assertion helpers for tests"""
    
    @staticmethod
    def equal(actual: Any, expected: Any, message: str = "") -> None:
        if actual != expected:
            raise AssertionError(
                f"{message}\nExpected: {expected}\nActual: {actual}" if message else
                f"Expected {expected} but got {actual}"
            )
    
    @staticmethod
    def not_equal(actual: Any, unexpected: Any, message: str = "") -> None:
        if actual == unexpected:
            raise AssertionError(
                f"{message}\nValue should not equal {unexpected}" if message else
                f"Value should not equal {unexpected}"
            )
    
    @staticmethod
    def true(condition: bool, message: str = "") -> None:
        if not condition:
            raise AssertionError(message or "Expected True but got False")
    
    @staticmethod
    def false(condition: bool, message: str = "") -> None:
        if condition:
            raise AssertionError(message or "Expected False but got True")
    
    @staticmethod
    def greater_than(actual: Union[int, float], expected: Union[int, float], message: str = "") -> None:
        if actual <= expected:
            raise AssertionError(
                f"{message}\nExpected > {expected} but got {actual}" if message else
                f"Expected > {expected} but got {actual}"
            )
    
    @staticmethod
    def less_than(actual: Union[int, float], expected: Union[int, float], message: str = "") -> None:
        if actual >= expected:
            raise AssertionError(
                f"{message}\nExpected < {expected} but got {actual}" if message else
                f"Expected < {expected} but got {actual}"
            )
    
    @staticmethod
    def contains(container: Any, item: Any, message: str = "") -> None:
        if item not in container:
            raise AssertionError(
                f"{message}\n{item} not found in {container}" if message else
                f"{item} not found in container"
            )
    
    @staticmethod
    def not_contains(container: Any, item: Any, message: str = "") -> None:
        if item in container:
            raise AssertionError(
                f"{message}\n{item} should not be in {container}" if message else
                f"{item} should not be in container"
            )
    
    @staticmethod
    def raises(exception_type: type, func: Callable, message: str = "") -> None:
        try:
            func()
            raise AssertionError(
                message or f"Expected {exception_type.__name__} to be raised"
            )
        except exception_type:
            pass
    
    @staticmethod
    def almost_equal(actual: float, expected: float, tolerance: float = 0.0001, message: str = "") -> None:
        if abs(actual - expected) > tolerance:
            raise AssertionError(
                f"{message}\nExpected {expected} ± {tolerance} but got {actual}" if message else
                f"Expected {expected} ± {tolerance} but got {actual}"
            )
    
    @staticmethod
    def is_instance(obj: Any, expected_type: type, message: str = "") -> None:
        if not isinstance(obj, expected_type):
            raise AssertionError(
                f"{message}\nExpected type {expected_type.__name__} but got {type(obj).__name__}" if message else
                f"Expected type {expected_type.__name__} but got {type(obj).__name__}"
            )
    
    @staticmethod
    def revert(tx_result: Dict, message: str = "") -> None:
        """Check if transaction reverted"""
        if tx_result.get("status") == 1:
            raise AssertionError(message or "Expected transaction to revert")
    
    @staticmethod
    def succeed(tx_result: Dict, message: str = "") -> None:
        """Check if transaction succeeded"""
        if tx_result.get("status") != 1:
            raise AssertionError(message or "Expected transaction to succeed")


class TestFramework:
    """
    Main testing framework for smart contracts
    """
    
    def __init__(self):
        self._suites: Dict[str, TestSuite] = {}
        self._current_suite: Optional[str] = None
        self._fixtures: Dict[str, Any] = {}
        self._hooks: Dict[str, List[Callable]] = {
            "before_all": [],
            "after_all": [],
            "before_each": [],
            "after_each": []
        }
    
    def create_suite(self, name: str, description: str = "") -> TestSuite:
        """Create a new test suite"""
        suite = TestSuite(name=name, description=description)
        self._suites[name] = suite
        return suite
    
    def add_test(
        self,
        name: str,
        test_func: Callable,
        suite_name: str = "default",
        test_type: TestType = TestType.UNIT,
        **kwargs
    ) -> None:
        """Add a test to a suite"""
        if suite_name not in self._suites:
            self.create_suite(suite_name)
        
        test_case = TestCase(
            name=name,
            test_func=test_func,
            test_type=test_type,
            **kwargs
        )
        self._suites[suite_name].add_test(test_case)
    
    def test(self, name: str = None, test_type: TestType = TestType.UNIT, **kwargs):
        """Decorator to add a test"""
        def decorator(func: Callable):
            test_name = name or func.__name__
            self.add_test(test_name, func, test_type=test_type, **kwargs)
            return func
        return decorator
    
    def before_all(self, func: Callable) -> Callable:
        """Hook to run before all tests"""
        self._hooks["before_all"].append(func)
        return func
    
    def after_all(self, func: Callable) -> Callable:
        """Hook to run after all tests"""
        self._hooks["after_all"].append(func)
        return func
    
    def before_each(self, func: Callable) -> Callable:
        """Hook to run before each test"""
        self._hooks["before_each"].append(func)
        return func
    
    def after_each(self, func: Callable) -> Callable:
        """Hook to run after each test"""
        self._hooks["after_each"].append(func)
        return func
    
    def fixture(self, name: str) -> Callable:
        """Decorator to register a fixture"""
        def decorator(func: Callable):
            self._fixtures[name] = func
            return func
        return decorator
    
    def get_fixture(self, name: str) -> Any:
        """Get a fixture value"""
        if name not in self._fixtures:
            raise KeyError(f"Fixture '{name}' not found")
        
        func = self._fixtures[name]
        if callable(func):
            return func()
        return func
    
    async def run_test(self, test_case: TestCase, context: Dict[str, Any] = None) -> TestResult:
        """Run a single test"""
        if test_case.skip:
            return TestResult(
                name=test_case.name,
                status=TestStatus.SKIPPED,
                duration=0,
                message=test_case.skip_reason
            )
        
        context = context or {}
        start_time = time.time()
        logs = []
        assertions = 0
        
        try:
            # Run before_each hooks
            for hook in self._hooks["before_each"]:
                await self._call_async(hook, context)
            
            # Run test setup
            if test_case.setup:
                await self._call_async(test_case.setup, context)
            
            # Run the test
            if test_case.test_func:
                await self._call_async(test_case.test_func, context)
            
            # Run test teardown
            if test_case.teardown:
                await self._call_async(test_case.teardown, context)
            
            # Run after_each hooks
            for hook in self._hooks["after_each"]:
                await self._call_async(hook, context)
            
            duration = time.time() - start_time
            
            return TestResult(
                name=test_case.name,
                status=TestStatus.PASSED,
                duration=duration,
                assertions=assertions
            )
            
        except AssertionError as e:
            duration = time.time() - start_time
            return TestResult(
                name=test_case.name,
                status=TestStatus.FAILED,
                duration=duration,
                error=str(e),
                logs=logs
            )
        except Exception as e:
            duration = time.time() - start_time
            return TestResult(
                name=test_case.name,
                status=TestStatus.ERROR,
                duration=duration,
                error=f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}",
                logs=logs
            )
    
    async def run_suite(self, suite: TestSuite) -> TestReport:
        """Run all tests in a suite"""
        results = []
        context = {}
        
        # Run before_all hooks
        for hook in self._hooks["before_all"]:
            await self._call_async(hook, context)
        
        # Run suite setup
        if suite.setup_all:
            await self._call_async(suite.setup_all, context)
        
        # Run tests
        if suite.parallel:
            tasks = [self.run_test(tc, context) for tc in suite.test_cases]
            results = await asyncio.gather(*tasks)
        else:
            for test_case in suite.test_cases:
                result = await self.run_test(test_case, context)
                results.append(result)
        
        # Run suite teardown
        if suite.teardown_all:
            await self._call_async(suite.teardown_all, context)
        
        # Run after_all hooks
        for hook in self._hooks["after_all"]:
            await self._call_async(hook, context)
        
        # Calculate stats
        passed = sum(1 for r in results if r.status == TestStatus.PASSED)
        failed = sum(1 for r in results if r.status == TestStatus.FAILED)
        skipped = sum(1 for r in results if r.status == TestStatus.SKIPPED)
        errors = sum(1 for r in results if r.status == TestStatus.ERROR)
        total_duration = sum(r.duration for r in results)
        
        return TestReport(
            suite_name=suite.name,
            total_tests=len(results),
            passed=passed,
            failed=failed,
            skipped=skipped,
            errors=errors,
            duration=total_duration,
            results=results
        )
    
    async def run_all(self, filter_suite: str = None) -> List[TestReport]:
        """Run all test suites"""
        reports = []
        
        suites_to_run = [self._suites[filter_suite]] if filter_suite else list(self._suites.values())
        
        for suite in suites_to_run:
            report = await self.run_suite(suite)
            reports.append(report)
        
        return reports
    
    async def _call_async(self, func: Callable, context: Dict[str, Any] = None) -> Any:
        """Call function, handling both sync and async"""
        context = context or {}
        
        # Inject context if function expects it
        sig = inspect.signature(func)
        if 'context' in sig.parameters:
            result = func(context)
        else:
            result = func()
        
        # Handle async functions
        if asyncio.iscoroutine(result):
            result = await result
        
        return result
    
    def get_summary(self, reports: List[TestReport]) -> Dict[str, Any]:
        """Get summary of test reports"""
        total_tests = sum(r.total_tests for r in reports)
        total_passed = sum(r.passed for r in reports)
        total_failed = sum(r.failed for r in reports)
        total_skipped = sum(r.skipped for r in reports)
        total_errors = sum(r.errors for r in reports)
        total_duration = sum(r.duration for r in reports)
        
        return {
            "total_tests": total_tests,
            "passed": total_passed,
            "failed": total_failed,
            "skipped": total_skipped,
            "errors": total_errors,
            "duration": total_duration,
            "success_rate": (total_passed / total_tests * 100) if total_tests > 0 else 0
        }
    
    def print_report(self, report: TestReport) -> None:
        """Print test report to console"""
        print(f"\n{'='*60}")
        print(f"Test Suite: {report.suite_name}")
        print(f"{'='*60}")
        
        for result in report.results:
            status_icon = {
                TestStatus.PASSED: "✓",
                TestStatus.FAILED: "✗",
                TestStatus.SKIPPED: "○",
                TestStatus.ERROR: "!"
            }.get(result.status, "?")
            
            print(f"  {status_icon} {result.name} ({result.duration:.3f}s)")
            
            if result.error:
                print(f"    Error: {result.error[:100]}...")
        
        print(f"\n{'-'*60}")
        print(f"Total: {report.total_tests} | Passed: {report.passed} | Failed: {report.failed} | Skipped: {report.skipped}")
        print(f"Duration: {report.duration:.3f}s | Success Rate: {report.success_rate:.1f}%")
        print(f"{'='*60}\n")