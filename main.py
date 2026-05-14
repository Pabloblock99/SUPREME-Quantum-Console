#!/usr/bin/env python3
"""
Main entry point for Quantum Cryptocurrency Console
"""
import asyncio
import sys
import argparse
from pathlib import Path


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Quantum Cryptocurrency Console - A comprehensive toolkit for quantum-enhanced cryptocurrency development",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start interactive console
  python -m quantum_crypto_console

  # Start web dashboard
  python -m quantum_crypto_console --web

  # Run deployment pipeline
  python -m quantum_crypto_console deploy contracts/MyContract.sol --network sepolia

  # Run security audit
  python -m quantum_crypto_console audit contracts/

  # Generate quantum keys
  python -m quantum_crypto_console keys --protocol bb84 --length 256

  # Execute a single command
  python -m quantum_crypto_console -c "quantum rng 256"
"""
    )
    
    parser.add_argument(
        "--web", "-w",
        action="store_true",
        help="Start the web dashboard"
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host for web dashboard (default: 0.0.0.0)"
    )
    parser.add_argument(
        "--port", "-p",
        type=int,
        default=8080,
        help="Port for web dashboard (default: 8080)"
    )
    parser.add_argument(
        "--config", "-c",
        help="Path to configuration file"
    )
    parser.add_argument(
        "--command", "-e",
        help="Execute a single command"
    )
    parser.add_argument(
        "--script", "-s",
        help="Path to script file to execute"
    )
    parser.add_argument(
        "--version", "-v",
        action="version",
        version="Quantum Cryptocurrency Console v1.0.0"
    )
    
    # Subcommands
    subparsers = parser.add_subparsers(dest="subcommand", help="Available commands")
    
    # Deploy subcommand
    deploy_parser = subparsers.add_parser("deploy", help="Deploy contracts")
    deploy_parser.add_argument("contract", help="Contract file path")
    deploy_parser.add_argument("--network", default="sepolia", help="Target network")
    deploy_parser.add_argument("--no-verify", action="store_true", help="Skip verification")
    deploy_parser.add_argument("--no-tests", action="store_true", help="Skip tests")
    deploy_parser.add_argument("--report", help="Output report path")
    
    # Audit subcommand
    audit_parser = subparsers.add_parser("audit", help="Run security audit")
    audit_parser.add_argument("directory", help="Directory to audit")
    audit_parser.add_argument("--report", help="Output report path")
    
    # Keys subcommand
    keys_parser = subparsers.add_parser("keys", help="Generate quantum keys")
    keys_parser.add_argument("--length", type=int, default=256, help="Key length")
    keys_parser.add_argument("--protocol", default="bb84", choices=["bb84", "e91"])
    keys_parser.add_argument("--report", help="Output report path")
    
    # Test subcommand
    test_parser = subparsers.add_parser("test", help="Run tests")
    test_parser.add_argument("path", default="tests/", help="Test path")
    test_parser.add_argument("--coverage", action="store_true", help="Generate coverage")
    
    args = parser.parse_args()
    
    # Handle subcommands
    if args.subcommand:
        handle_subcommand(args)
        return
    
    # Handle web mode
    if args.web:
        start_web_dashboard(args.host, args.port)
        return
    
    # Handle command execution
    if args.command:
        execute_single_command(args.command, args.config)
        return
    
    # Handle script execution
    if args.script:
        execute_script(args.script, args.config)
        return
    
    # Default: start interactive console
    start_interactive_console(args.config)


def handle_subcommand(args):
    """Handle subcommand execution"""
    from quantum_crypto_console.scripts.automate import AutomationScripts
    
    scripts = AutomationScripts()
    
    async def run():
        if args.subcommand == "deploy":
            result = await scripts.full_deployment_pipeline(
                contract_path=args.contract,
                network=args.network,
                verify=not args.no_verify,
                run_tests=not args.no_tests
            )
            if args.report:
                scripts.generate_report(args.report, result)
        
        elif args.subcommand == "audit":
            result = await scripts.security_audit(args.directory)
            if args.report:
                scripts.generate_report(args.report, result)
        
        elif args.subcommand == "keys":
            result = await scripts.generate_quantum_keys(
                key_length=args.length,
                protocol=args.protocol
            )
            if args.report:
                scripts.generate_report(args.report, result)
        
        elif args.subcommand == "test":
            result = await scripts.console.test_framework.run_tests(args.path)
            print(f"\nTest Results:")
            print(f"  Passed: {result['passed']}")
            print(f"  Failed: {result['failed']}")
            print(f"  Duration: {result['duration']:.2f}s")
    
    asyncio.run(run())


def start_web_dashboard(host: str, port: int):
    """Start the web dashboard"""
    from quantum_crypto_console.web import run_server
    print(f"\n🚀 Starting Quantum Crypto Console Web Dashboard...")
    print(f"   Host: {host}")
    print(f"   Port: {port}")
    run_server(host=host, port=port)


def execute_single_command(command: str, config_path: str = None):
    """Execute a single console command"""
    from quantum_crypto_console.core import QuantumCryptoConsole
    
    console = QuantumCryptoConsole(config_path=config_path)
    console.execute(command)


def execute_script(script_path: str, config_path: str = None):
    """Execute a script file"""
    from quantum_crypto_console.core import QuantumCryptoConsole
    
    console = QuantumCryptoConsole(config_path=config_path)
    console.run_script(script_path)


def start_interactive_console(config_path: str = None):
    """Start the interactive console"""
    from quantum_crypto_console.core import QuantumCryptoConsole
    
    console = QuantumCryptoConsole(config_path=config_path)
    console.start()


if __name__ == "__main__":
    main()