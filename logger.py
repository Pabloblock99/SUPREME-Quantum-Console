"""
Logging and reporting system for Quantum Cryptocurrency Console
"""
import logging
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum
import json
import csv
from io import StringIO


class LogLevel(Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class LogEntry:
    """Represents a single log entry"""
    timestamp: datetime
    level: LogLevel
    message: str
    module: str = "console"
    extra: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level.value,
            "message": self.message,
            "module": self.module,
            "extra": self.extra
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict())
    
    def __str__(self) -> str:
        ts = self.timestamp.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        return f"[{ts}] [{self.level.value:8}] [{self.module}] {self.message}"


class QuantumLogger:
    """
    Advanced logging system with multiple handlers and report generation.
    """
    
    def __init__(
        self,
        name: str = "quantum_crypto",
        log_dir: Optional[str] = None,
        level: LogLevel = LogLevel.INFO,
        console_output: bool = True
    ):
        self.name = name
        self.level = level
        self.log_dir = Path(log_dir) if log_dir else Path("logs")
        self.console_output = console_output
        
        # Internal storage
        self._entries: List[LogEntry] = []
        self._handlers: List[logging.Handler] = []
        self._filters: List[callable] = []
        
        # Setup Python logger
        self._logger = logging.getLogger(name)
        self._logger.setLevel(getattr(logging, level.value))
        
        # Create log directory
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Setup default handlers
        if console_output:
            self._setup_console_handler()
        self._setup_file_handler()
    
    def _setup_console_handler(self):
        """Setup console output handler"""
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(logging.DEBUG)
        
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        
        self._logger.addHandler(handler)
        self._handlers.append(handler)
    
    def _setup_file_handler(self):
        """Setup file output handler"""
        log_file = self.log_dir / f"{self.name}_{datetime.now().strftime('%Y%m%d')}.log"
        handler = logging.FileHandler(log_file)
        handler.setLevel(logging.DEBUG)
        
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)
        
        self._logger.addHandler(handler)
        self._handlers.append(handler)
    
    def add_handler(self, handler: logging.Handler):
        """Add a custom handler"""
        self._logger.addHandler(handler)
        self._handlers.append(handler)
    
    def add_filter(self, filter_func: callable):
        """Add a filter function for log entries"""
        self._filters.append(filter_func)
    
    def _should_log(self, entry: LogEntry) -> bool:
        """Check if entry passes all filters"""
        for f in self._filters:
            if not f(entry):
                return False
        return True
    
    def _log(self, level: LogLevel, message: str, module: str = "console", **extra):
        """Internal logging method"""
        entry = LogEntry(
            timestamp=datetime.now(),
            level=level,
            message=message,
            module=module,
            extra=extra
        )
        
        self._entries.append(entry)
        
        if self._should_log(entry):
            log_method = getattr(self._logger, level.value.lower())
            log_method(message, extra={"module": module, **extra})
    
    # Public logging methods
    def debug(self, message: str, module: str = "console", **extra):
        self._log(LogLevel.DEBUG, message, module, **extra)
    
    def info(self, message: str, module: str = "console", **extra):
        self._log(LogLevel.INFO, message, module, **extra)
    
    def warning(self, message: str, module: str = "console", **extra):
        self._log(LogLevel.WARNING, message, module, **extra)
    
    def error(self, message: str, module: str = "console", **extra):
        self._log(LogLevel.ERROR, message, module, **extra)
    
    def critical(self, message: str, module: str = "console", **extra):
        self._log(LogLevel.CRITICAL, message, module, **extra)
    
    # Specialized logging methods
    def log_quantum_operation(self, operation: str, qubits: int, result: Any = None):
        """Log a quantum computing operation"""
        self.info(
            f"Quantum operation: {operation}",
            module="quantum",
            operation=operation,
            qubits=qubits,
            result=str(result) if result else None
        )
    
    def log_transaction(self, tx_hash: str, network: str, status: str):
        """Log a blockchain transaction"""
        self.info(
            f"Transaction {tx_hash}: {status}",
            module="blockchain",
            tx_hash=tx_hash,
            network=network,
            status=status
        )
    
    def log_deployment(self, contract: str, address: str, network: str):
        """Log a contract deployment"""
        self.info(
            f"Deployed {contract} at {address} on {network}",
            module="deployment",
            contract=contract,
            address=address,
            network=network
        )
    
    def log_security_issue(self, severity: str, issue: str, file: str = None):
        """Log a security issue"""
        level = LogLevel.WARNING if severity.lower() in ["low", "medium"] else LogLevel.ERROR
        self._log(
            level,
            f"Security issue [{severity}]: {issue}",
            module="security",
            severity=severity,
            file=file
        )
    
    def log_test_result(self, test_name: str, passed: bool, duration: float):
        """Log a test result"""
        level = LogLevel.INFO if passed else LogLevel.WARNING
        self._log(
            level,
            f"Test {test_name}: {'PASSED' if passed else 'FAILED'} ({duration:.2f}s)",
            module="testing",
            test_name=test_name,
            passed=passed,
            duration=duration
        )
    
    # Query and export methods
    def get_entries(
        self,
        level: Optional[LogLevel] = None,
        module: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[LogEntry]:
        """Query log entries with filters"""
        entries = self._entries
        
        if level:
            entries = [e for e in entries if e.level == level]
        if module:
            entries = [e for e in entries if e.module == module]
        if start_time:
            entries = [e for e in entries if e.timestamp >= start_time]
        if end_time:
            entries = [e for e in entries if e.timestamp <= end_time]
        
        return entries
    
    def export_to_json(self, filepath: str, **filters):
        """Export log entries to JSON file"""
        entries = self.get_entries(**filters)
        
        with open(filepath, 'w') as f:
            json.dump([e.to_dict() for e in entries], f, indent=2)
        
        self.info(f"Exported {len(entries)} log entries to {filepath}")
    
    def export_to_csv(self, filepath: str, **filters):
        """Export log entries to CSV file"""
        entries = self.get_entries(**filters)
        
        with open(filepath, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['timestamp', 'level', 'module', 'message'])
            
            for entry in entries:
                writer.writerow([
                    entry.timestamp.isoformat(),
                    entry.level.value,
                    entry.module,
                    entry.message
                ])
        
        self.info(f"Exported {len(entries)} log entries to {filepath}")
    
    def clear_entries(self):
        """Clear all stored log entries"""
        self._entries.clear()
        self.info("Log entries cleared")


class ReportGenerator:
    """Generate comprehensive reports from log data and operations"""
    
    def __init__(self, logger: QuantumLogger):
        self.logger = logger
    
    def generate_summary_report(self, output_path: Optional[str] = None) -> str:
        """Generate a summary report of all activities"""
        entries = self.logger.get_entries()
        
        # Calculate statistics
        total_entries = len(entries)
        level_counts = {}
        module_counts = {}
        
        for entry in entries:
            level_counts[entry.level.value] = level_counts.get(entry.level.value, 0) + 1
            module_counts[entry.module] = module_counts.get(entry.module, 0) + 1
        
        # Build report
        report = StringIO()
        report.write("=" * 60 + "\n")
        report.write("QUANTUM CRYPTOCURRENCY CONSOLE - SUMMARY REPORT\n")
        report.write("=" * 60 + "\n\n")
        report.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        report.write(f"Total Log Entries: {total_entries}\n\n")
        
        report.write("Entries by Level:\n")
        for level, count in sorted(level_counts.items()):
            report.write(f"  {level}: {count}\n")
        
        report.write("\nEntries by Module:\n")
        for module, count in sorted(module_counts.items(), key=lambda x: -x[1]):
            report.write(f"  {module}: {count}\n")
        
        # Add errors and warnings
        errors = self.logger.get_entries(level=LogLevel.ERROR)
        warnings = self.logger.get_entries(level=LogLevel.WARNING)
        
        if errors:
            report.write("\n" + "-" * 40 + "\n")
            report.write("ERRORS:\n")
            for e in errors[-10:]:
                report.write(f"  [{e.timestamp}] {e.message}\n")
        
        if warnings:
            report.write("\n" + "-" * 40 + "\n")
            report.write("WARNINGS:\n")
            for w in warnings[-10:]:
                report.write(f"  [{w.timestamp}] {w.message}\n")
        
        report.write("\n" + "=" * 60 + "\n")
        
        result = report.getvalue()
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(result)
            self.logger.info(f"Report saved to {output_path}")
        
        return result
    
    def generate_test_report(self, output_path: Optional[str] = None) -> str:
        """Generate a test results report"""
        test_entries = self.logger.get_entries(module="testing")
        
        report = StringIO()
        report.write("=" * 60 + "\n")
        report.write("TEST RESULTS REPORT\n")
        report.write("=" * 60 + "\n\n")
        
        passed = sum(1 for e in test_entries if e.extra.get("passed", False))
        failed = len(test_entries) - passed
        
        report.write(f"Total Tests: {len(test_entries)}\n")
        report.write(f"Passed: {passed}\n")
        report.write(f"Failed: {failed}\n")
        report.write(f"Pass Rate: {passed/len(test_entries)*100:.1f}%\n" if test_entries else "N/A\n")
        
        if test_entries:
            report.write("\n" + "-" * 40 + "\n")
            report.write("Test Details:\n")
            for e in test_entries:
                status = "✓ PASSED" if e.extra.get("passed") else "✗ FAILED"
                report.write(f"  {status} {e.extra.get('test_name', 'Unknown')} ({e.extra.get('duration', 0):.2f}s)\n")
        
        result = report.getvalue()
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(result)
        
        return result
    
    def generate_deployment_report(self, output_path: Optional[str] = None) -> str:
        """Generate a deployment history report"""
        deploy_entries = self.logger.get_entries(module="deployment")
        
        report = StringIO()
        report.write("=" * 60 + "\n")
        report.write("DEPLOYMENT HISTORY REPORT\n")
        report.write("=" * 60 + "\n\n")
        
        report.write(f"Total Deployments: {len(deploy_entries)}\n\n")
        
        for e in deploy_entries:
            contract = e.extra.get("contract", "Unknown")
            address = e.extra.get("address", "Unknown")
            network = e.extra.get("network", "Unknown")
            report.write(f"  [{e.timestamp}]\n")
            report.write(f"    Contract: {contract}\n")
            report.write(f"    Address: {address}\n")
            report.write(f"    Network: {network}\n\n")
        
        result = report.getvalue()
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(result)
        
        return result
    
    def generate_security_report(self, output_path: Optional[str] = None) -> str:
        """Generate a security analysis report"""
        security_entries = self.logger.get_entries(module="security")
        
        report = StringIO()
        report.write("=" * 60 + "\n")
        report.write("SECURITY ANALYSIS REPORT\n")
        report.write("=" * 60 + "\n\n")
        
        critical = [e for e in security_entries if e.extra.get("severity") == "critical"]
        high = [e for e in security_entries if e.extra.get("severity") == "high"]
        medium = [e for e in security_entries if e.extra.get("severity") == "medium"]
        low = [e for e in security_entries if e.extra.get("severity") == "low"]
        
        report.write(f"Total Issues: {len(security_entries)}\n")
        report.write(f"  Critical: {len(critical)}\n")
        report.write(f"  High: {len(high)}\n")
        report.write(f"  Medium: {len(medium)}\n")
        report.write(f"  Low: {len(low)}\n\n")
        
        for severity_name, entries in [("CRITICAL", critical), ("HIGH", high), ("MEDIUM", medium), ("LOW", low)]:
            if entries:
                report.write(f"\n{severity_name} ISSUES:\n")
                report.write("-" * 40 + "\n")
                for e in entries:
                    report.write(f"  [{e.timestamp}]\n")
                    report.write(f"    {e.message}\n")
                    if e.extra.get("file"):
                        report.write(f"    File: {e.extra['file']}\n")
        
        result = report.getvalue()
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(result)
        
        return result


# Global logger instance
_global_logger: Optional[QuantumLogger] = None


def get_logger(name: str = "quantum_crypto", **kwargs) -> QuantumLogger:
    """Get or create the global logger instance"""
    global _global_logger
    if _global_logger is None:
        _global_logger = QuantumLogger(name=name, **kwargs)
    return _global_logger


def setup_logging(
    log_dir: str = "logs",
    level: str = "INFO",
    console: bool = True
) -> QuantumLogger:
    """Setup logging configuration"""
    return get_logger(
        log_dir=log_dir,
        level=LogLevel[level.upper()],
        console_output=console
    )