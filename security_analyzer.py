"""
Security Analyzer Module - Smart contract security analysis
Supports vulnerability detection, static analysis, and security best practices
"""

import asyncio
import re
import json
from typing import Optional, Dict, Any, List, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class Severity(Enum):
    """Vulnerability severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFORMATIONAL = "informational"
    OPTIMIZATION = "optimization"


class VulnerabilityCategory(Enum):
    """Categories of vulnerabilities"""
    REENTRANCY = "reentrancy"
    ACCESS_CONTROL = "access_control"
    ARITHMETIC = "arithmetic"
    UNCHECKED_RETURN = "unchecked_return"
    DENIAL_OF_SERVICE = "denial_of_service"
    FRONT_RUNNING = "front_running"
    TIMESTAMP_MANIPULATION = "timestamp_manipulation"
    RANDOMNESS = "randomness"
    DELEGATE_CALL = "delegate_call"
    SELF_DESTRUCT = "self_destruct"
    INTEGER_OVERFLOW = "integer_overflow"
    UNPROTECTED_FUNCTION = "unprotected_function"
    TX_ORIGIN = "tx_origin"
    VISIBILITY = "visibility"
    STORAGE = "storage"
    LOGIC = "logic"


@dataclass
class Location:
    """Code location for vulnerability"""
    file: str = ""
    line: int = 0
    column: int = 0
    snippet: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "file": self.file,
            "line": self.line,
            "column": self.column,
            "snippet": self.snippet
        }


@dataclass
class Vulnerability:
    """Detected vulnerability"""
    name: str
    category: VulnerabilityCategory
    severity: Severity
    description: str
    location: Location
    recommendation: str
    references: List[str] = field(default_factory=list)
    confidence: float = 1.0
    impact: str = ""
    exploit_scenario: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category.value,
            "severity": self.severity.value,
            "description": self.description,
            "location": self.location.to_dict(),
            "recommendation": self.recommendation,
            "references": self.references,
            "confidence": self.confidence,
            "impact": self.impact,
            "exploit_scenario": self.exploit_scenario
        }


@dataclass
class VulnerabilityReport:
    """Complete security analysis report"""
    contract_name: str
    total_issues: int
    critical: int
    high: int
    medium: int
    low: int
    informational: int
    vulnerabilities: List[Vulnerability] = field(default_factory=list)
    analysis_time: float = 0.0
    analyzed_lines: int = 0
    
    @property
    def has_critical_issues(self) -> bool:
        return self.critical > 0
    
    @property
    def security_score(self) -> int:
        """Calculate security score (0-100)"""
        if self.total_issues == 0:
            return 100
        
        penalty = (
            self.critical * 25 +
            self.high * 15 +
            self.medium * 8 +
            self.low * 3 +
            self.informational * 1
        )
        
        return max(0, 100 - penalty)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_name": self.contract_name,
            "total_issues": self.total_issues,
            "critical": self.critical,
            "high": self.high,
            "medium": self.medium,
            "low": self.low,
            "informational": self.informational,
            "security_score": self.security_score,
            "analysis_time": self.analysis_time,
            "analyzed_lines": self.analyzed_lines,
            "vulnerabilities": [v.to_dict() for v in self.vulnerabilities]
        }
    
    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


class SecurityAnalyzer:
    """
    Smart contract security analyzer
    Performs static analysis to detect vulnerabilities
    """
    
    # Vulnerability detection patterns
    PATTERNS = {
        "reentrancy": {
            "pattern": r"\.call\s*\{.*value.*\}\s*\(\s*\"\"\s*\)",
            "description": "Potential reentrancy vulnerability with low-level call",
            "severity": Severity.HIGH,
            "recommendation": "Use Checks-Effects-Interactions pattern or ReentrancyGuard"
        },
        "tx_origin": {
            "pattern": r"tx\.origin",
            "description": "Use of tx.origin for authentication",
            "severity": Severity.MEDIUM,
            "recommendation": "Use msg.sender instead of tx.origin for authentication"
        },
        "unchecked_return": {
            "pattern": r"(?:\.call|\.send|\.delegatecall)\s*\([^)]*\)(?!\s*(?:==|!=|require|if|assert))",
            "description": "Unchecked return value of low-level call",
            "severity": Severity.MEDIUM,
            "recommendation": "Check the return value of the call and handle failures"
        },
        "self_destruct": {
            "pattern": r"selfdestruct\s*\(",
            "description": "Contract uses selfdestruct",
            "severity": Severity.HIGH,
            "recommendation": "Ensure selfdestruct is properly protected"
        },
        "delegate_call": {
            "pattern": r"delegatecall\s*\(",
            "description": "Contract uses delegatecall",
            "severity": Severity.HIGH,
            "recommendation": "Ensure delegatecall target is trusted and immutable"
        },
        "timestamp_dependence": {
            "pattern": r"block\.timestamp",
            "description": "Use of block.timestamp for critical logic",
            "severity": Severity.LOW,
            "recommendation": "Avoid using block.timestamp for randomness or critical decisions"
        },
        "block_number_dependence": {
            "pattern": r"block\.number",
            "description": "Use of block.number for critical logic",
            "severity": Severity.LOW,
            "recommendation": "Be aware miners can manipulate block.number within limits"
        },
        "unchecked_math": {
            "pattern": r"(?:\+\+|--|[\+\-\*\/]\s*\w+)(?!\s*(?:checked| SafeMath))",
            "description": "Potential unchecked arithmetic",
            "severity": Severity.MEDIUM,
            "recommendation": "Use Solidity 0.8+ for automatic overflow checks or SafeMath"
        },
        "visibility": {
            "pattern": r"function\s+\w+\s*\([^)]*\)\s*(?:public|external|internal|private)?\s*(?!\s*(?:public|external|internal|private))",
            "description": "Function without explicit visibility",
            "severity": Severity.LOW,
            "recommendation": "Always declare function visibility explicitly"
        },
        "unprotected_selfdestruct": {
            "pattern": r"function.*selfdestruct",
            "description": "Potential unprotected selfdestruct",
            "severity": Severity.CRITICAL,
            "recommendation": "Protect selfdestruct with proper access control"
        },
        "eth_send": {
            "pattern": r"\.send\s*\(",
            "description": "Use of send() which forwards only 2300 gas",
            "severity": Severity.LOW,
            "recommendation": "Consider using call() with proper reentrancy protection"
        },
        "assembly": {
            "pattern": r"assembly\s*\{",
            "description": "Use of inline assembly",
            "severity": Severity.INFORMATIONAL,
            "recommendation": "Review assembly code carefully for security issues"
        },
        "ecrecover": {
            "pattern": r"ecrecover\s*\(",
            "description": "Use of ecrecover for signature verification",
            "severity": Severity.MEDIUM,
            "recommendation": "Use OpenZeppelin's ECDSA library for safer signature verification"
        },
        "keccak256_random": {
            "pattern": r"keccak256\s*\([^)]*abi\.encodePacked[^)]*\)",
            "description": "Potential weak randomness",
            "severity": Severity.MEDIUM,
            "recommendation": "Use Chainlink VRF or similar for secure randomness"
        },
        "extcodesize": {
            "pattern": r"extcodesize",
            "description": "Use of extcodesize for contract detection",
            "severity": Severity.LOW,
            "recommendation": "Extcodesize can be bypassed during construction"
        }
    }
    
    # Function visibility patterns
    VISIBILITY_PATTERNS = {
        "public": r"function\s+\w+\s*\([^)]*\)\s*public",
        "external": r"function\s+\w+\s*\([^)]*\)\s*external",
        "internal": r"function\s+\w+\s*\([^)]*\)\s*internal",
        "private": r"function\s+\w+\s*\([^)]*\)\s*private"
    }
    
    def __init__(self):
        self._results: Dict[str, VulnerabilityReport] = {}
    
    def analyze_source(
        self,
        source_code: str,
        contract_name: str = "Unknown"
    ) -> VulnerabilityReport:
        """
        Perform static analysis on Solidity source code
        """
        import time
        start_time = time.time()
        
        vulnerabilities = []
        lines = source_code.split('\n')
        
        # Pattern-based analysis
        for vuln_type, config in self.PATTERNS.items():
            pattern = config["pattern"]
            
            for match in re.finditer(pattern, source_code, re.MULTILINE):
                # Find line number
                line_num = source_code[:match.start()].count('\n') + 1
                line_content = lines[line_num - 1] if line_num <= len(lines) else ""
                
                vuln = Vulnerability(
                    name=f"{vuln_type.replace('_', ' ').title()}",
                    category=VulnerabilityCategory[vuln_type.upper()] if vuln_type.upper() in VulnerabilityCategory.__members__ else VulnerabilityCategory.LOGIC,
                    severity=config["severity"],
                    description=config["description"],
                    location=Location(
                        line=line_num,
                        snippet=line_content.strip()
                    ),
                    recommendation=config["recommendation"],
                    confidence=0.8
                )
                vulnerabilities.append(vuln)
        
        # Additional checks
        vulnerabilities.extend(self._check_access_control(source_code, lines))
        vulnerabilities.extend(self._check_uninitialized_state(source_code, lines))
        vulnerabilities.extend(self._check_proxy_patterns(source_code, lines))
        
        # Count severities
        critical = sum(1 for v in vulnerabilities if v.severity == Severity.CRITICAL)
        high = sum(1 for v in vulnerabilities if v.severity == Severity.HIGH)
        medium = sum(1 for v in vulnerabilities if v.severity == Severity.MEDIUM)
        low = sum(1 for v in vulnerabilities if v.severity == Severity.LOW)
        informational = sum(1 for v in vulnerabilities if v.severity == Severity.INFORMATIONAL)
        
        analysis_time = time.time() - start_time
        
        report = VulnerabilityReport(
            contract_name=contract_name,
            total_issues=len(vulnerabilities),
            critical=critical,
            high=high,
            medium=medium,
            low=low,
            informational=informational,
            vulnerabilities=vulnerabilities,
            analysis_time=analysis_time,
            analyzed_lines=len(lines)
        )
        
        self._results[contract_name] = report
        return report
    
    def _check_access_control(
        self,
        source_code: str,
        lines: List[str]
    ) -> List[Vulnerability]:
        """Check for access control issues"""
        vulnerabilities = []
        
        # Check for functions without access control
        sensitive_functions = ['mint', 'burn', 'withdraw', 'transferOwnership', 'pause', 'unpause']
        
        for i, line in enumerate(lines, 1):
            for func in sensitive_functions:
                if re.search(rf"function\s+{func}\s*\(", line, re.IGNORECASE):
                    # Check if line has access control
                    if not re.search(r"onlyOwner|onlyAdmin|onlyRole|require\s*\([^)]*msg\.sender", lines[min(i, len(lines)) - 1] + lines[min(i+1, len(lines)) - 1] if i < len(lines) else ""):
                        vulnerabilities.append(Vulnerability(
                            name="Unprotected Sensitive Function",
                            category=VulnerabilityCategory.ACCESS_CONTROL,
                            severity=Severity.HIGH,
                            description=f"Function '{func}' may lack proper access control",
                            location=Location(
                                line=i,
                                snippet=line.strip()
                            ),
                            recommendation="Add appropriate access control modifier (e.g., onlyOwner)",
                            confidence=0.7
                        ))
        
        return vulnerabilities
    
    def _check_uninitialized_state(
        self,
        source_code: str,
        lines: List[str]
    ) -> List[Vulnerability]:
        """Check for uninitialized state variables"""
        vulnerabilities = []
        
        # Check for uninitialized address variables
        for i, line in enumerate(lines, 1):
            if re.search(r"address\s+(?:public\s+)?(?:private\s+)?(?:internal\s+)?\w+\s*;", line):
                if " = " not in line:
                    vulnerabilities.append(Vulnerability(
                        name="Uninitialized State Variable",
                        category=VulnerabilityCategory.STORAGE,
                        severity=Severity.LOW,
                        description="State variable may be uninitialized",
                        location=Location(
                            line=i,
                            snippet=line.strip()
                        ),
                        recommendation="Initialize state variables explicitly",
                        confidence=0.6
                    ))
        
        return vulnerabilities
    
    def _check_proxy_patterns(
        self,
        source_code: str,
        lines: List[str]
    ) -> List[Vulnerability]:
        """Check for proxy-related issues"""
        vulnerabilities = []
        
        # Check for storage collisions in upgradeable contracts
        if "Initializable" in source_code or "ERC1967" in source_code:
            for i, line in enumerate(lines, 1):
                # Check for state variable declarations after upgradeable pattern
                if re.search(r"(?:uint\d*|address|bool|bytes\d*|string)\s+(?:public\s+)?(?:private\s+)?\w+\s*;", line):
                    if "storage" not in line.lower() and "slot" not in line.lower():
                        vulnerabilities.append(Vulnerability(
                            name="Potential Storage Collision",
                            category=VulnerabilityCategory.STORAGE,
                            severity=Severity.MEDIUM,
                            description="State variable in upgradeable contract may cause storage collision",
                            location=Location(
                                line=i,
                                snippet=line.strip()
                            ),
                            recommendation="Use storage gaps or named storage slots for upgradeable contracts",
                            confidence=0.5
                        ))
        
        return vulnerabilities
    
    def analyze_bytecode(self, bytecode: str) -> VulnerabilityReport:
        """
        Perform basic analysis on bytecode
        """
        vulnerabilities = []
        
        # Check for known vulnerable patterns in bytecode
        patterns = {
            "selfdestruct": "43",  # SELFDESTRUCT opcode
            "delegatecall": "f4",  # DELEGATECALL opcode
            "create2": "f5",  # CREATE2 opcode
            "staticcall": "fa",  # STATICCALL opcode
        }
        
        for name, opcode in patterns.items():
            if opcode in bytecode.lower():
                vulnerabilities.append(Vulnerability(
                    name=f"Bytecode contains {name.upper()}",
                    category=VulnerabilityCategory.LOGIC,
                    severity=Severity.INFORMATIONAL,
                    description=f"Contract bytecode contains {name.upper()} opcode",
                    location=Location(),
                    recommendation="Review the use of this opcode for security implications",
                    confidence=0.9
                ))
        
        return VulnerabilityReport(
            contract_name="BytecodeAnalysis",
            total_issues=len(vulnerabilities),
            critical=0,
            high=0,
            medium=0,
            low=sum(1 for v in vulnerabilities if v.severity == Severity.LOW),
            informational=len(vulnerabilities),
            vulnerabilities=vulnerabilities
        )
    
    def get_best_practices(self) -> List[Dict[str, str]]:
        """Get security best practices checklist"""
        return [
            {
                "category": "Access Control",
                "practice": "Use Ownable or AccessControl for sensitive functions",
                "reference": "OpenZeppelin Access Control"
            },
            {
                "category": "Reentrancy",
                "practice": "Use ReentrancyGuard for functions making external calls",
                "reference": "OpenZeppelin ReentrancyGuard"
            },
            {
                "category": "Integer Arithmetic",
                "practice": "Use Solidity 0.8+ for automatic overflow checks",
                "reference": "Solidity 0.8 Release Notes"
            },
            {
                "category": "Randomness",
                "practice": "Use Chainlink VRF for secure randomness",
                "reference": "Chainlink VRF Documentation"
            },
            {
                "category": "Oracle",
                "practice": "Use decentralized oracles for price feeds",
                "reference": "Chainlink Price Feeds"
            },
            {
                "category": "Upgradeability",
                "practice": "Use UUPS or Transparent proxy patterns",
                "reference": "OpenZeppelin Upgrades"
            },
            {
                "category": "Signature",
                "practice": "Use ECDSA library for signature verification",
                "reference": "OpenZeppelin ECDSA"
            },
            {
                "category": "Pausability",
                "practice": "Implement Pausable for emergency stops",
                "reference": "OpenZeppelin Pausable"
            },
            {
                "category": "Events",
                "practice": "Emit events for all state changes",
                "reference": "Solidity Events Best Practices"
            },
            {
                "category": "Testing",
                "practice": "Achieve 100% test coverage for all functions",
                "reference": "Foundry/Hardhat Testing"
            }
        ]
    
    def print_report(self, report: VulnerabilityReport) -> None:
        """Print security report to console"""
        print(f"\n{'='*70}")
        print(f"Security Analysis Report: {report.contract_name}")
        print(f"{'='*70}")
        print(f"Security Score: {report.security_score}/100")
        print(f"Total Issues: {report.total_issues}")
        print(f"  Critical: {report.critical}")
        print(f"  High: {report.high}")
        print(f"  Medium: {report.medium}")
        print(f"  Low: {report.low}")
        print(f"  Informational: {report.informational}")
        print(f"{'='*70}")
        
        for vuln in report.vulnerabilities:
            severity_colors = {
                Severity.CRITICAL: "🔴",
                Severity.HIGH: "🟠",
                Severity.MEDIUM: "🟡",
                Severity.LOW: "🔵",
                Severity.INFORMATIONAL: "ℹ️"
            }
            
            icon = severity_colors.get(vuln.severity, "⚪")
            print(f"\n{icon} {vuln.name} [{vuln.severity.value.upper()}]")
            print(f"   Line {vuln.location.line}: {vuln.location.snippet}")
            print(f"   {vuln.description}")
            print(f"   Recommendation: {vuln.recommendation}")
        
        print(f"\n{'='*70}\n")