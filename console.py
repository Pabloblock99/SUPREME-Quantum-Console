"""
Main Quantum Cryptocurrency Console
Integrates all modules for a unified interface
"""
import asyncio
import sys
import traceback
from typing import Optional, Dict, Any, List, Callable
from pathlib import Path
from datetime import datetime
import json
import shlex

from .config_manager import ConfigManager, get_config

# Quantum imports
from ..quantum import (
    QuantumCore,
    QuantumRNG,
    QuantumKeyDistribution,
    QuantumCircuits,
    QuantumBackend
)

# Blockchain imports
from ..blockchain import (
    Web3Manager,
    WalletManager,
    SmartContractManager,
    TransactionManager,
    NetworkType
)

# Testing imports
from ..testing import (
    TestFramework,
    ContractTester,
    SecurityAnalyzer
)

# Deployment imports
from ..deployment import (
    ContractDeployer,
    NetworkManager,
    ContractVerifier
)


class ConsoleCommand:
    """Represents a console command"""
    
    def __init__(
        self,
        name: str,
        description: str,
        handler: Callable,
        aliases: List[str] = None,
        usage: str = "",
        examples: List[str] = None
    ):
        self.name = name
        self.description = description
        self.handler = handler
        self.aliases = aliases or []
        self.usage = usage
        self.examples = examples or []
    
    def __repr__(self):
        return f"ConsoleCommand({self.name})"


class QuantumCryptoConsole:
    """
    Main console interface for quantum cryptocurrency development.
    Provides unified access to all modules through CLI and programmatic API.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_manager = ConfigManager(config_path)
        self.config = self.config_manager.config
        
        # Core components (lazy initialization)
        self._quantum_core: Optional[QuantumCore] = None
        self._quantum_rng: Optional[QuantumRNG] = None
        self._qkd: Optional[QuantumKeyDistribution] = None
        self._quantum_circuits: Optional[QuantumCircuits] = None
        
        self._web3_manager: Optional[Web3Manager] = None
        self._wallet_manager: Optional[WalletManager] = None
        self._contract_manager: Optional[SmartContractManager] = None
        self._transaction_manager: Optional[TransactionManager] = None
        
        self._test_framework: Optional[TestFramework] = None
        self._contract_tester: Optional[ContractTester] = None
        self._security_analyzer: Optional[SecurityAnalyzer] = None
        
        self._deployer: Optional[ContractDeployer] = None
        self._network_manager: Optional[NetworkManager] = None
        self._verifier: Optional[ContractVerifier] = None
        
        # Console state
        self.running = False
        self.history: List[str] = []
        self.variables: Dict[str, Any] = {}
        self.output_callbacks: List[Callable] = []
        
        # Register commands
        self.commands: Dict[str, ConsoleCommand] = {}
        self._register_default_commands()
    
    # ============ Lazy Properties ============
    
    @property
    def quantum_core(self) -> QuantumCore:
        if self._quantum_core is None:
            backend = QuantumBackend(self.config.quantum.default_backend)
            self._quantum_core = QuantumCore(backend=backend)
        return self._quantum_core
    
    @property
    def quantum_rng(self) -> QuantumRNG:
        if self._quantum_rng is None:
            self._quantum_rng = QuantumRNG(backend=self.quantum_core.backend)
        return self._quantum_rng
    
    @property
    def qkd(self) -> QuantumKeyDistribution:
        if self._qkd is None:
            self._qkd = QuantumKeyDistribution()
        return self._qkd
    
    @property
    def quantum_circuits(self) -> QuantumCircuits:
        if self._quantum_circuits is None:
            self._quantum_circuits = QuantumCircuits()
        return self._quantum_circuits
    
    @property
    def web3_manager(self) -> Web3Manager:
        if self._web3_manager is None:
            network = NetworkType(self.config.deployment.default_network)
            self._web3_manager = Web3Manager(network=network)
        return self._web3_manager
    
    @property
    def wallet_manager(self) -> WalletManager:
        if self._wallet_manager is None:
            self._wallet_manager = WalletManager()
        return self._wallet_manager
    
    @property
    def contract_manager(self) -> SmartContractManager:
        if self._contract_manager is None:
            self._contract_manager = SmartContractManager(web3_manager=self.web3_manager)
        return self._contract_manager
    
    @property
    def transaction_manager(self) -> TransactionManager:
        if self._transaction_manager is None:
            self._transaction_manager = TransactionManager(web3_manager=self.web3_manager)
        return self._transaction_manager
    
    @property
    def test_framework(self) -> TestFramework:
        if self._test_framework is None:
            self._test_framework = TestFramework()
        return self._test_framework
    
    @property
    def contract_tester(self) -> ContractTester:
        if self._contract_tester is None:
            self._contract_tester = ContractTester()
        return self._contract_tester
    
    @property
    def security_analyzer(self) -> SecurityAnalyzer:
        if self._security_analyzer is None:
            self._security_analyzer = SecurityAnalyzer()
        return self._security_analyzer
    
    @property
    def deployer(self) -> ContractDeployer:
        if self._deployer is None:
            self._deployer = ContractDeployer(
                web3_manager=self.web3_manager,
                config=self.config_manager
            )
        return self._deployer
    
    @property
    def network_manager(self) -> NetworkManager:
        if self._network_manager is None:
            self._network_manager = NetworkManager(config=self.config_manager)
        return self._network_manager
    
    @property
    def verifier(self) -> ContractVerifier:
        if self._verifier is None:
            self._verifier = ContractVerifier()
        return self._verifier
    
    # ============ Output System ============
    
    def output(self, message: str, level: str = "INFO"):
        """Output a message to console and callbacks"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted = f"[{timestamp}] [{level}] {message}"
        print(formatted)
        
        for callback in self.output_callbacks:
            callback(formatted, level)
    
    def add_output_callback(self, callback: Callable):
        """Add a callback for output messages"""
        self.output_callbacks.append(callback)
    
    # ============ Command System ============
    
    def register_command(self, command: ConsoleCommand):
        """Register a new command"""
        self.commands[command.name] = command
        for alias in command.aliases:
            self.commands[alias] = command
    
    def _register_default_commands(self):
        """Register all default console commands"""
        
        # === System Commands ===
        self.register_command(ConsoleCommand(
            name="help",
            description="Show available commands",
            handler=self._cmd_help,
            aliases=["?", "h"],
            usage="help [command]",
            examples=["help", "help quantum", "help deploy"]
        ))
        
        self.register_command(ConsoleCommand(
            name="exit",
            description="Exit the console",
            handler=self._cmd_exit,
            aliases=["quit", "q"],
            usage="exit"
        ))
        
        self.register_command(ConsoleCommand(
            name="clear",
            description="Clear the console screen",
            handler=self._cmd_clear,
            aliases=["cls"],
            usage="clear"
        ))
        
        self.register_command(ConsoleCommand(
            name="history",
            description="Show command history",
            handler=self._cmd_history,
            aliases=["hist"],
            usage="history [n]"
        ))
        
        self.register_command(ConsoleCommand(
            name="config",
            description="Show or modify configuration",
            handler=self._cmd_config,
            usage="config [get|set] [key] [value]",
            examples=["config get", "config get quantum.default_backend", "config set quantum.default_backend qiskit"]
        ))
        
        # === Quantum Commands ===
        self.register_command(ConsoleCommand(
            name="quantum",
            description="Quantum computing operations",
            handler=self._cmd_quantum,
            aliases=["q"],
            usage="quantum <subcommand> [args]",
            examples=[
                "quantum info",
                "quantum rng 256",
                "quantum qkd bb84 128",
                "quantum circuit grover 8"
            ]
        ))
        
        # === Blockchain Commands ===
        self.register_command(ConsoleCommand(
            name="blockchain",
            description="Blockchain operations",
            handler=self._cmd_blockchain,
            aliases=["bc", "chain"],
            usage="blockchain <subcommand> [args]",
            examples=[
                "blockchain info",
                "blockchain balance 0x...",
                "blockchain block 12345"
            ]
        ))
        
        # === Wallet Commands ===
        self.register_command(ConsoleCommand(
            name="wallet",
            description="Wallet management operations",
            handler=self._cmd_wallet,
            aliases=["w"],
            usage="wallet <subcommand> [args]",
            examples=[
                "wallet create",
                "wallet import <private_key>",
                "wallet list",
                "wallet balance"
            ]
        ))
        
        # === Contract Commands ===
        self.register_command(ConsoleCommand(
            name="contract",
            description="Smart contract operations",
            handler=self._cmd_contract,
            aliases=["sc", "contracts"],
            usage="contract <subcommand> [args]",
            examples=[
                "contract compile contracts/MyContract.sol",
                "contract deploy MyContract --args 'arg1,arg2'",
                "contract call 0x... methodName arg1 arg2"
            ]
        ))
        
        # === Testing Commands ===
        self.register_command(ConsoleCommand(
            name="test",
            description="Testing operations",
            handler=self._cmd_test,
            aliases=["t"],
            usage="test <subcommand> [args]",
            examples=[
                "test run tests/",
                "test coverage contracts/MyContract.sol",
                "test fuzz MyContract methodName"
            ]
        ))
        
        # === Security Commands ===
        self.register_command(ConsoleCommand(
            name="security",
            description="Security analysis operations",
            handler=self._cmd_security,
            aliases=["sec", "audit"],
            usage="security <subcommand> [args]",
            examples=[
                "security analyze contracts/MyContract.sol",
                "security scan contracts/"
            ]
        ))
        
        # === Deployment Commands ===
        self.register_command(ConsoleCommand(
            name="deploy",
            description="Deployment operations",
            handler=self._cmd_deploy,
            aliases=["d"],
            usage="deploy <subcommand> [args]",
            examples=[
                "deploy contract MyContract --network sepolia",
                "deploy verify 0x... --network mainnet",
                "deploy status"
            ]
        ))
        
        # === Network Commands ===
        self.register_command(ConsoleCommand(
            name="network",
            description="Network management operations",
            handler=self._cmd_network,
            aliases=["net"],
            usage="network <subcommand> [args]",
            examples=[
                "network list",
                "network switch ethereum",
                "network add custom ..."
            ]
        ))
    
    # ============ Command Handlers ============
    
    def _cmd_help(self, args: List[str]):
        """Show help for commands"""
        if not args:
            self.output("\n" + "="*60)
            self.output("QUANTUM CRYPTOCURRENCY CONSOLE")
            self.output("="*60 + "\n")
            
            categories = {
                "System": ["help", "exit", "clear", "history", "config"],
                "Quantum": ["quantum"],
                "Blockchain": ["blockchain", "wallet", "contract"],
                "Testing": ["test", "security"],
                "Deployment": ["deploy", "network"]
            }
            
            for category, cmds in categories.items():
                self.output(f"\n{category} Commands:")
                for cmd_name in cmds:
                    if cmd_name in self.commands:
                        cmd = self.commands[cmd_name]
                        aliases = f" ({', '.join(cmd.aliases)})" if cmd.aliases else ""
                        self.output(f"  {cmd_name}{aliases}: {cmd.description}")
            
            self.output("\nType 'help <command>' for detailed usage.")
        else:
            cmd_name = args[0].lower()
            if cmd_name in self.commands:
                cmd = self.commands[cmd_name]
                self.output(f"\n{cmd.name}: {cmd.description}")
                if cmd.usage:
                    self.output(f"Usage: {cmd.usage}")
                if cmd.examples:
                    self.output("Examples:")
                    for ex in cmd.examples:
                        self.output(f"  {ex}")
            else:
                self.output(f"Unknown command: {cmd_name}", "ERROR")
    
    def _cmd_exit(self, args: List[str]):
        """Exit the console"""
        self.output("Goodbye!")
        self.running = False
    
    def _cmd_clear(self, args: List[str]):
        """Clear the screen"""
        print("\033[2J\033[H", end="")
    
    def _cmd_history(self, args: List[str]):
        """Show command history"""
        n = int(args[0]) if args else 20
        history = self.history[-n:]
        for i, cmd in enumerate(history):
            self.output(f"{len(self.history) - len(history) + i}: {cmd}")
    
    def _cmd_config(self, args: List[str]):
        """Configuration management"""
        if not args:
            self.output(self.config_manager.get_summary())
        elif args[0] == "get":
            if len(args) > 1:
                value = self.config_manager.get(args[1])
                self.output(f"{args[1]} = {value}")
            else:
                self.output(self.config_manager.get_summary())
        elif args[0] == "set":
            if len(args) >= 3:
                key, value = args[1], " ".join(args[2:])
                self.config_manager.set(key, value)
                self.output(f"Set {key} = {value}")
            else:
                self.output("Usage: config set <key> <value>", "ERROR")
        else:
            self.output(f"Unknown config command: {args[0]}", "ERROR")
    
    def _cmd_quantum(self, args: List[str]):
        """Quantum operations"""
        if not args:
            self.output("Quantum commands: info, rng, qkd, circuit, backend")
            return
        
        subcmd = args[0].lower()
        
        if subcmd == "info":
            self.output(f"Quantum Backend: {self.config.quantum.default_backend}")
            self.output(f"Qubits Available: {self.config.quantum.max_qubits}")
            if self._quantum_core:
                info = self.quantum_core.get_backend_info()
                for key, value in info.items():
                    self.output(f"  {key}: {value}")
        
        elif subcmd == "rng":
            bits = int(args[1]) if len(args) > 1 else 256
            self.output(f"Generating {bits} random bits using quantum RNG...")
            random_bytes = self.quantum_rng.generate(bits // 8)
            hex_value = random_bytes.hex()
            self.output(f"Random bytes: {hex_value}")
            self.output(f"As integer: {int.from_bytes(random_bytes, 'big')}")
        
        elif subcmd == "qkd":
            protocol = args[1].lower() if len(args) > 1 else "bb84"
            key_length = int(args[2]) if len(args) > 2 else 256
            
            self.output(f"Simulating {protocol.upper()} protocol for {key_length} bit key...")
            
            if protocol == "bb84":
                result = self.qkd.simulate_bb84(key_length)
            elif protocol == "e91":
                result = self.qkd.simulate_e91(key_length)
            else:
                self.output(f"Unknown protocol: {protocol}", "ERROR")
                return
            
            self.output(f"Key generated: {result['key'].hex() if result['key'] else 'N/A'}")
            self.output(f"QBER: {result['qber']:.4f}")
            self.output(f"Key length: {result['key_length']}")
            self.output(f"Secure: {result['secure']}")
        
        elif subcmd == "circuit":
            circuit_type = args[1].lower() if len(args) > 1 else "grover"
            qubits = int(args[2]) if len(args) > 2 else 4
            
            self.output(f"Creating {circuit_type} circuit with {qubits} qubits...")
            
            if circuit_type == "grover":
                circuit = self.quantum_circuits.create_grovers_search(qubits)
            elif circuit_type == "hash":
                circuit = self.quantum_circuits.create_quantum_hash(qubits)
            elif circuit_type == "commitment":
                circuit = self.quantum_circuits.create_commitment_scheme(qubits)
            else:
                self.output(f"Unknown circuit type: {circuit_type}", "ERROR")
                return
            
            self.output(f"Circuit depth: {circuit.depth()}")
            self.output(f"Gate count: {sum(circuit.count_ops().values())}")
            self.output(f"Operations: {circuit.count_ops()}")
        
        elif subcmd == "backend":
            if len(args) > 1:
                backend_name = args[1].lower()
                try:
                    new_backend = QuantumBackend(backend_name)
                    self._quantum_core = QuantumCore(backend=new_backend)
                    self.output(f"Switched to {backend_name} backend")
                except Exception as e:
                    self.output(f"Error switching backend: {e}", "ERROR")
            else:
                self.output(f"Current backend: {self.config.quantum.default_backend}")
        
        else:
            self.output(f"Unknown quantum command: {subcmd}", "ERROR")
    
    def _cmd_blockchain(self, args: List[str]):
        """Blockchain operations"""
        if not args:
            self.output("Blockchain commands: info, balance, block, tx, gas")
            return
        
        subcmd = args[0].lower()
        
        if subcmd == "info":
            w3 = self.web3_manager.w3
            self.output(f"Connected: {w3.is_connected()}")
            self.output(f"Chain ID: {w3.eth.chain_id}")
            self.output(f"Latest Block: {w3.eth.block_number}")
            self.output(f"Gas Price: {w3.eth.gas_price} wei")
        
        elif subcmd == "balance":
            if len(args) > 1:
                address = args[1]
                balance = self.web3_manager.get_balance(address)
                eth_balance = self.web3_manager.w3.from_wei(balance, 'ether')
                self.output(f"Balance: {eth_balance} ETH ({balance} wei)")
            else:
                self.output("Usage: blockchain balance <address>", "ERROR")
        
        elif subcmd == "block":
            if len(args) > 1:
                block_id = int(args[1]) if args[1].isdigit() else args[1]
                block = self.web3_manager.get_block(block_id)
                self.output(f"Block #{block['number']}")
                self.output(f"  Hash: {block['hash'].hex()}")
                self.output(f"  Transactions: {len(block['transactions'])}")
                self.output(f"  Gas Used: {block['gasUsed']}")
            else:
                self.output("Usage: blockchain block <number/hash>", "ERROR")
        
        elif subcmd == "gas":
            gas_price = self.web3_manager.w3.eth.gas_price
            self.output(f"Current Gas Price: {gas_price} wei")
            self.output(f"  Gwei: {gas_price / 1e9:.2f}")
            self.output(f"  ETH: {gas_price / 1e18:.10f}")
        
        else:
            self.output(f"Unknown blockchain command: {subcmd}", "ERROR")
    
    def _cmd_wallet(self, args: List[str]):
        """Wallet operations"""
        if not args:
            self.output("Wallet commands: create, import, list, balance, sign")
            return
        
        subcmd = args[0].lower()
        
        if subcmd == "create":
            wallet = self.wallet_manager.create_wallet()
            self.output("New wallet created!")
            self.output(f"  Address: {wallet.address}")
            self.output(f"  Private Key: 0x{wallet.key.hex()}")
            self.output("  ⚠️  Save your private key securely!")
        
        elif subcmd == "import":
            if len(args) > 1:
                private_key = args[1]
                if not private_key.startswith("0x"):
                    private_key = "0x" + private_key
                wallet = self.wallet_manager.import_wallet(private_key)
                self.output(f"Wallet imported: {wallet.address}")
            else:
                self.output("Usage: wallet import <private_key>", "ERROR")
        
        elif subcmd == "list":
            wallets = self.wallet_manager.list_wallets()
            if wallets:
                for i, addr in enumerate(wallets):
                    self.output(f"  [{i}] {addr}")
            else:
                self.output("No wallets loaded")
        
        elif subcmd == "balance":
            if len(args) > 1:
                address = args[1]
            elif self.wallet_manager.default_wallet:
                address = self.wallet_manager.default_wallet.address
            else:
                self.output("No wallet selected. Use: wallet balance <address>", "ERROR")
                return
            
            balance = self.web3_manager.get_balance(address)
            eth_balance = self.web3_manager.w3.from_wei(balance, 'ether')
            self.output(f"Balance ({address}): {eth_balance} ETH")
        
        else:
            self.output(f"Unknown wallet command: {subcmd}", "ERROR")
    
    def _cmd_contract(self, args: List[str]):
        """Contract operations"""
        if not args:
            self.output("Contract commands: compile, deploy, call, send, abi")
            return
        
        subcmd = args[0].lower()
        
        if subcmd == "compile":
            if len(args) > 1:
                path = args[1]
                self.output(f"Compiling {path}...")
                result = self.contract_manager.compile_contract(path)
                
                for name, info in result.items():
                    self.output(f"\nContract: {name}")
                    self.output(f"  ABI: {len(info['abi'])} functions/events")
                    if 'bin' in info:
                        self.output(f"  Bytecode: {len(info['bin'])} bytes")
            else:
                self.output("Usage: contract compile <path>", "ERROR")
        
        elif subcmd == "deploy":
            if len(args) > 1:
                contract_name = args[1]
                # Parse additional args
                constructor_args = []
                if "--args" in args:
                    idx = args.index("--args")
                    if idx + 1 < len(args):
                        constructor_args = args[idx + 1].split(",")
                
                self.output(f"Deploying {contract_name}...")
                result = self.contract_manager.deploy_contract(
                    contract_name,
                    constructor_args=constructor_args
                )
                self.output(f"Deployed at: {result['address']}")
                self.output(f"Tx Hash: {result['tx_hash']}")
            else:
                self.output("Usage: contract deploy <name> [--args arg1,arg2,...]", "ERROR")
        
        elif subcmd == "call":
            if len(args) >= 3:
                address = args[1]
                method = args[2]
                call_args = args[3:] if len(args) > 3 else []
                
                result = self.contract_manager.call_method(
                    address, method, *call_args
                )
                self.output(f"Result: {result}")
            else:
                self.output("Usage: contract call <address> <method> [args...]", "ERROR")
        
        else:
            self.output(f"Unknown contract command: {subcmd}", "ERROR")
    
    def _cmd_test(self, args: List[str]):
        """Testing operations"""
        if not args:
            self.output("Test commands: run, coverage, fuzz, gas")
            return
        
        subcmd = args[0].lower()
        
        if subcmd == "run":
            if len(args) > 1:
                path = args[1]
                self.output(f"Running tests in {path}...")
                results = asyncio.run(self.test_framework.run_tests(path))
                self.output(f"\nResults:")
                self.output(f"  Passed: {results['passed']}")
                self.output(f"  Failed: {results['failed']}")
                self.output(f"  Skipped: {results['skipped']}")
                self.output(f"  Duration: {results['duration']:.2f}s")
            else:
                self.output("Usage: test run <path>", "ERROR")
        
        elif subcmd == "coverage":
            if len(args) > 1:
                path = args[1]
                self.output(f"Analyzing coverage for {path}...")
                coverage = self.contract_tester.measure_coverage(path)
                self.output(f"Line Coverage: {coverage['line']:.1%}")
                self.output(f"Branch Coverage: {coverage['branch']:.1%}")
                self.output(f"Function Coverage: {coverage['function']:.1%}")
            else:
                self.output("Usage: test coverage <contract_path>", "ERROR")
        
        elif subcmd == "fuzz":
            if len(args) >= 3:
                contract = args[1]
                method = args[2]
                runs = int(args[3]) if len(args) > 3 else 1000
                
                self.output(f"Fuzzing {contract}.{method} ({runs} runs)...")
                result = self.contract_tester.fuzz_test(contract, method, runs=runs)
                self.output(f"Fuzzing complete:")
                self.output(f"  Total runs: {result['runs']}")
                self.output(f"  Errors found: {result['errors']}")
                if result['failures']:
                    self.output("  Failures:")
                    for f in result['failures'][:5]:
                        self.output(f"    - {f}")
            else:
                self.output("Usage: test fuzz <contract> <method> [runs]", "ERROR")
        
        else:
            self.output(f"Unknown test command: {subcmd}", "ERROR")
    
    def _cmd_security(self, args: List[str]):
        """Security analysis operations"""
        if not args:
            self.output("Security commands: analyze, scan, report")
            return
        
        subcmd = args[0].lower()
        
        if subcmd == "analyze":
            if len(args) > 1:
                path = args[1]
                self.output(f"Analyzing {path} for vulnerabilities...")
                
                result = self.security_analyzer.analyze(path)
                
                self.output(f"\nSecurity Analysis Results:")
                self.output(f"  Issues found: {len(result['issues'])}")
                self.output(f"  Risk level: {result['risk_level']}")
                
                if result['issues']:
                    self.output("\nIssues:")
                    for issue in result['issues']:
                        self.output(f"  [{issue['severity']}] {issue['title']}")
                        self.output(f"    Line {issue['line']}: {issue['description']}")
            else:
                self.output("Usage: security analyze <path>", "ERROR")
        
        elif subcmd == "scan":
            if len(args) > 1:
                directory = args[1]
                self.output(f"Scanning {directory}...")
                
                results = self.security_analyzer.scan_directory(directory)
                
                total_issues = sum(len(r['issues']) for r in results.values())
                self.output(f"\nScan complete:")
                self.output(f"  Files scanned: {len(results)}")
                self.output(f"  Total issues: {total_issues}")
                
                for file, result in results.items():
                    if result['issues']:
                        self.output(f"\n{file}:")
                        for issue in result['issues'][:3]:
                            self.output(f"  [{issue['severity']}] {issue['title']}")
            else:
                self.output("Usage: security scan <directory>", "ERROR")
        
        else:
            self.output(f"Unknown security command: {subcmd}", "ERROR")
    
    def _cmd_deploy(self, args: List[str]):
        """Deployment operations"""
        if not args:
            self.output("Deploy commands: contract, verify, status, network")
            return
        
        subcmd = args[0].lower()
        
        if subcmd == "contract":
            if len(args) > 1:
                contract_name = args[1]
                network = self.config.deployment.default_network
                
                if "--network" in args:
                    idx = args.index("--network")
                    if idx + 1 < len(args):
                        network = args[idx + 1]
                
                self.output(f"Deploying {contract_name} to {network}...")
                
                result = asyncio.run(self.deployer.deploy(
                    contract_name,
                    network=network
                ))
                
                self.output(f"Deployment complete!")
                self.output(f"  Address: {result['address']}")
                self.output(f"  Tx Hash: {result['tx_hash']}")
                self.output(f"  Gas Used: {result['gas_used']}")
            else:
                self.output("Usage: deploy contract <name> [--network <network>]", "ERROR")
        
        elif subcmd == "verify":
            if len(args) > 1:
                address = args[1]
                network = self.config.deployment.default_network
                
                if "--network" in args:
                    idx = args.index("--network")
                    if idx + 1 < len(args):
                        network = args[idx + 1]
                
                self.output(f"Verifying contract at {address} on {network}...")
                
                result = asyncio.run(self.verifier.verify(
                    address,
                    network=network
                ))
                
                if result['success']:
                    self.output(f"Verification successful!")
                    self.output(f"  URL: {result['url']}")
                else:
                    self.output(f"Verification failed: {result['error']}", "ERROR")
            else:
                self.output("Usage: deploy verify <address> [--network <network>]", "ERROR")
        
        elif subcmd == "status":
            status = self.deployer.get_deployment_status()
            self.output(f"Deployment Status:")
            self.output(f"  Active Deployments: {status['active']}")
            self.output(f"  Pending: {status['pending']}")
            self.output(f"  Failed: {status['failed']}")
        
        else:
            self.output(f"Unknown deploy command: {subcmd}", "ERROR")
    
    def _cmd_network(self, args: List[str]):
        """Network operations"""
        if not args:
            self.output("Network commands: list, switch, info, add")
            return
        
        subcmd = args[0].lower()
        
        if subcmd == "list":
            networks = self.network_manager.list_networks()
            self.output("Available Networks:")
            for name, info in networks.items():
                current = " (current)" if name == self.config.deployment.default_network else ""
                self.output(f"  {name}{current}: {info['rpc_url']}")
        
        elif subcmd == "switch":
            if len(args) > 1:
                network = args[1]
                self.network_manager.switch_network(network)
                self._web3_manager = None  # Reset to use new network
                self.output(f"Switched to {network} network")
            else:
                self.output("Usage: network switch <name>", "ERROR")
        
        elif subcmd == "info":
            info = self.network_manager.get_current_network_info()
            self.output(f"Current Network: {info['name']}")
            self.output(f"  Chain ID: {info['chain_id']}")
            self.output(f"  RPC URL: {info['rpc_url']}")
            self.output(f"  Explorer: {info['explorer']}")
        
        else:
            self.output(f"Unknown network command: {subcmd}", "ERROR")
    
    # ============ Command Execution ============
    
    def execute(self, command_line: str):
        """Execute a command line"""
        command_line = command_line.strip()
        if not command_line:
            return
        
        self.history.append(command_line)
        
        try:
            parts = shlex.split(command_line)
        except ValueError as e:
            self.output(f"Parse error: {e}", "ERROR")
            return
        
        cmd_name = parts[0].lower()
        args = parts[1:]
        
        # Check for variable assignment
        if "=" in cmd_name:
            var_name, _, value = command_line.partition("=")
            self.variables[var_name.strip()] = value.strip()
            self.output(f"Set {var_name.strip()} = {value.strip()}")
            return
        
        # Find command
        if cmd_name in self.commands:
            cmd = self.commands[cmd_name]
            try:
                cmd.handler(args)
            except Exception as e:
                self.output(f"Error executing {cmd_name}: {e}", "ERROR")
                self.output(traceback.format_exc(), "DEBUG")
        else:
            self.output(f"Unknown command: {cmd_name}. Type 'help' for available commands.", "ERROR")
    
    def start(self):
        """Start the interactive console"""
        self.running = True
        
        print("\n" + "="*60)
        print("QUANTUM CRYPTOCURRENCY CONSOLE v1.0.0")
        print("="*60)
        print("Type 'help' for available commands, 'exit' to quit.\n")
        
        while self.running:
            try:
                prompt = "qcrypto> "
                command = input(prompt)
                self.execute(command)
            except KeyboardInterrupt:
                print("\nUse 'exit' to quit.")
            except EOFError:
                print("\nGoodbye!")
                self.running = False
            except Exception as e:
                self.output(f"Console error: {e}", "ERROR")
    
    def run_script(self, script_path: str):
        """Run a script file"""
        with open(script_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    self.output(f"> {line}")
                    self.execute(line)


# CLI Entry point
def main():
    """Main entry point for CLI"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Quantum Cryptocurrency Console"
    )
    parser.add_argument(
        '--config', '-c',
        help='Path to configuration file'
    )
    parser.add_argument(
        '--script', '-s',
        help='Path to script file to execute'
    )
    parser.add_argument(
        '--command', '-e',
        help='Execute a single command'
    )
    
    args = parser.parse_args()
    
    console = QuantumCryptoConsole(config_path=args.config)
    
    if args.command:
        console.execute(args.command)
    elif args.script:
        console.run_script(args.script)
    else:
        console.start()


if __name__ == '__main__':
    main()