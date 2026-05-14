"""
Automation scripts for Quantum Cryptocurrency Console
"""
import asyncio
import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime


class AutomationScripts:
    """Collection of automation scripts for common workflows"""
    
    def __init__(self):
        from ..core import QuantumCryptoConsole
        self.console = QuantumCryptoConsole()
    
    async def full_deployment_pipeline(
        self,
        contract_path: str,
        network: str = "sepolia",
        verify: bool = True,
        run_tests: bool = True
    ) -> Dict[str, Any]:
        """
        Execute full deployment pipeline:
        1. Compile contract
        2. Run security analysis
        3. Run tests
        4. Deploy to network
        5. Verify on explorer
        """
        results = {
            "started_at": datetime.now().isoformat(),
            "contract_path": contract_path,
            "network": network,
            "steps": {}
        }
        
        print(f"\n{'='*60}")
        print("FULL DEPLOYMENT PIPELINE")
        print(f"{'='*60}")
        
        # Step 1: Compile
        print("\n[1/5] Compiling contract...")
        try:
            compile_result = self.console.contract_manager.compile_contract(contract_path)
            results["steps"]["compile"] = {"success": True, "contracts": list(compile_result.keys())}
            print(f"✓ Compiled: {list(compile_result.keys())}")
        except Exception as e:
            results["steps"]["compile"] = {"success": False, "error": str(e)}
            print(f"✗ Compile failed: {e}")
            return results
        
        # Step 2: Security Analysis
        print("\n[2/5] Running security analysis...")
        try:
            security_result = self.console.security_analyzer.analyze(contract_path)
            results["steps"]["security"] = {
                "success": True,
                "issues": len(security_result.get("issues", [])),
                "risk_level": security_result.get("risk_level", "unknown")
            }
            
            if security_result.get("issues"):
                print(f"⚠ Found {len(security_result['issues'])} security issues")
                for issue in security_result["issues"][:5]:
                    print(f"  - [{issue['severity']}] {issue['title']}")
            else:
                print("✓ No security issues found")
        except Exception as e:
            results["steps"]["security"] = {"success": False, "error": str(e)}
            print(f"✗ Security analysis failed: {e}")
        
        # Step 3: Run Tests
        if run_tests:
            print("\n[3/5] Running tests...")
            try:
                test_result = await self.console.test_framework.run_tests("tests/")
                results["steps"]["tests"] = {
                    "success": test_result["failed"] == 0,
                    "passed": test_result["passed"],
                    "failed": test_result["failed"],
                    "duration": test_result["duration"]
                }
                
                if test_result["failed"] > 0:
                    print(f"✗ Tests failed: {test_result['failed']} failures")
                    results["success"] = False
                    return results
                print(f"✓ All tests passed ({test_result['passed']} tests)")
            except Exception as e:
                results["steps"]["tests"] = {"success": False, "error": str(e)}
                print(f"✗ Tests failed: {e}")
                return results
        else:
            print("\n[3/5] Skipping tests...")
            results["steps"]["tests"] = {"success": True, "skipped": True}
        
        # Step 4: Deploy
        print(f"\n[4/5] Deploying to {network}...")
        try:
            contract_name = Path(contract_path).stem
            deploy_result = await self.console.deployer.deploy(
                contract_name,
                network=network
            )
            results["steps"]["deploy"] = {
                "success": True,
                "address": deploy_result["address"],
                "tx_hash": deploy_result["tx_hash"],
                "gas_used": deploy_result.get("gas_used", 0)
            }
            print(f"✓ Deployed at: {deploy_result['address']}")
        except Exception as e:
            results["steps"]["deploy"] = {"success": False, "error": str(e)}
            print(f"✗ Deployment failed: {e}")
            return results
        
        # Step 5: Verify
        if verify:
            print(f"\n[5/5] Verifying on explorer...")
            try:
                verify_result = await self.console.verifier.verify(
                    results["steps"]["deploy"]["address"],
                    network=network
                )
                results["steps"]["verify"] = {
                    "success": verify_result.get("success", False),
                    "url": verify_result.get("url", "")
                }
                
                if verify_result.get("success"):
                    print(f"✓ Verified: {verify_result.get('url', '')}")
                else:
                    print(f"⚠ Verification pending or failed")
            except Exception as e:
                results["steps"]["verify"] = {"success": False, "error": str(e)}
                print(f"✗ Verification failed: {e}")
        else:
            print("\n[5/5] Skipping verification...")
            results["steps"]["verify"] = {"success": True, "skipped": True}
        
        results["completed_at"] = datetime.now().isoformat()
        results["success"] = all(
            step.get("success", False) 
            for step in results["steps"].values()
        )
        
        print(f"\n{'='*60}")
        print("PIPELINE COMPLETE" if results["success"] else "PIPELINE FAILED")
        print(f"{'='*60}\n")
        
        return results
    
    async def security_audit(self, directory: str) -> Dict[str, Any]:
        """
        Perform comprehensive security audit on contracts
        """
        print(f"\n{'='*60}")
        print("SECURITY AUDIT")
        print(f"{'='*60}\n")
        
        results = {
            "directory": directory,
            "started_at": datetime.now().isoformat(),
            "files": {}
        }
        
        # Find all Solidity files
        contracts_dir = Path(directory)
        solidity_files = list(contracts_dir.glob("**/*.sol"))
        
        total_issues = 0
        critical_count = 0
        high_count = 0
        
        for file_path in solidity_files:
            print(f"Analyzing: {file_path}")
            
            try:
                result = self.console.security_analyzer.analyze(str(file_path))
                results["files"][str(file_path)] = result
                
                issues = result.get("issues", [])
                total_issues += len(issues)
                
                for issue in issues:
                    if issue.get("severity") == "critical":
                        critical_count += 1
                    elif issue.get("severity") == "high":
                        high_count += 1
                
                if issues:
                    print(f"  Found {len(issues)} issues")
                else:
                    print("  ✓ No issues found")
                    
            except Exception as e:
                print(f"  ✗ Error: {e}")
                results["files"][str(file_path)] = {"error": str(e)}
        
        results["summary"] = {
            "files_scanned": len(solidity_files),
            "total_issues": total_issues,
            "critical": critical_count,
            "high": high_count
        }
        
        print(f"\n{'='*60}")
        print("AUDIT SUMMARY")
        print(f"{'='*60}")
        print(f"Files scanned: {len(solidity_files)}")
        print(f"Total issues: {total_issues}")
        print(f"  Critical: {critical_count}")
        print(f"  High: {high_count}")
        print(f"{'='*60}\n")
        
        return results
    
    async def generate_quantum_keys(
        self,
        key_length: int = 256,
        protocol: str = "bb84"
    ) -> Dict[str, Any]:
        """
        Generate quantum-resistant keys using QKD simulation
        """
        print(f"\n{'='*60}")
        print("QUANTUM KEY GENERATION")
        print(f"{'='*60}\n")
        
        print(f"Protocol: {protocol.upper()}")
        print(f"Key length: {key_length} bits")
        
        try:
            if protocol.lower() == "bb84":
                result = self.console.qkd.simulate_bb84(key_length)
            elif protocol.lower() == "e91":
                result = self.console.qkd.simulate_e91(key_length)
            else:
                raise ValueError(f"Unknown protocol: {protocol}")
            
            print(f"\nResults:")
            print(f"  QBER: {result['qber']:.4f}")
            print(f"  Key length: {result['key_length']}")
            print(f"  Secure: {result['secure']}")
            
            if result['key']:
                print(f"  Key: {result['key'].hex()[:32]}...")
            
            return {
                "success": True,
                "protocol": protocol,
                "key_length": result['key_length'],
                "qber": result['qber'],
                "secure": result['secure'],
                "key": result['key'].hex() if result['key'] else None
            }
            
        except Exception as e:
            print(f"✗ Error: {e}")
            return {"success": False, "error": str(e)}
    
    async def batch_deploy(
        self,
        contracts: List[Dict[str, Any]],
        network: str = "sepolia"
    ) -> Dict[str, Any]:
        """
        Deploy multiple contracts in sequence
        """
        print(f"\n{'='*60}")
        print("BATCH DEPLOYMENT")
        print(f"{'='*60}\n")
        
        results = {
            "network": network,
            "started_at": datetime.now().isoformat(),
            "deployments": []
        }
        
        for i, contract_config in enumerate(contracts, 1):
            name = contract_config.get("name")
            path = contract_config.get("path")
            args = contract_config.get("args", [])
            
            print(f"[{i}/{len(contracts)}] Deploying {name}...")
            
            try:
                result = await self.console.deployer.deploy(
                    name,
                    network=network,
                    constructor_args=args
                )
                
                results["deployments"].append({
                    "name": name,
                    "success": True,
                    "address": result["address"],
                    "tx_hash": result["tx_hash"]
                })
                
                print(f"  ✓ Deployed at: {result['address']}")
                
            except Exception as e:
                results["deployments"].append({
                    "name": name,
                    "success": False,
                    "error": str(e)
                })
                print(f"  ✗ Failed: {e}")
        
        results["completed_at"] = datetime.now().isoformat()
        results["summary"] = {
            "total": len(contracts),
            "successful": sum(1 for d in results["deployments"] if d["success"]),
            "failed": sum(1 for d in results["deployments"] if not d["success"])
        }
        
        print(f"\n{'='*60}")
        print(f"Completed: {results['summary']['successful']}/{results['summary']['total']}")
        print(f"{'='*60}\n")
        
        return results
    
    def generate_report(self, output_path: str, results: Dict[str, Any]):
        """Generate JSON report from results"""
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        print(f"Report saved to: {output_path}")


def main():
    """CLI entry point for automation scripts"""
    parser = argparse.ArgumentParser(description="Quantum Crypto Console Automation")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Deploy command
    deploy_parser = subparsers.add_parser("deploy", help="Full deployment pipeline")
    deploy_parser.add_argument("contract", help="Path to contract file")
    deploy_parser.add_argument("--network", default="sepolia", help="Target network")
    deploy_parser.add_argument("--no-verify", action="store_true", help="Skip verification")
    deploy_parser.add_argument("--no-tests", action="store_true", help="Skip tests")
    deploy_parser.add_argument("--report", help="Output report path")
    
    # Audit command
    audit_parser = subparsers.add_parser("audit", help="Security audit")
    audit_parser.add_argument("directory", help="Directory to audit")
    audit_parser.add_argument("--report", help="Output report path")
    
    # Keys command
    keys_parser = subparsers.add_parser("keys", help="Generate quantum keys")
    keys_parser.add_argument("--length", type=int, default=256, help="Key length in bits")
    keys_parser.add_argument("--protocol", default="bb84", choices=["bb84", "e91"])
    keys_parser.add_argument("--report", help="Output report path")
    
    # Batch deploy command
    batch_parser = subparsers.add_parser("batch", help="Batch deployment")
    batch_parser.add_argument("config", help="Path to batch config JSON")
    batch_parser.add_argument("--network", default="sepolia", help="Target network")
    batch_parser.add_argument("--report", help="Output report path")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    scripts = AutomationScripts()
    
    async def run():
        if args.command == "deploy":
            result = await scripts.full_deployment_pipeline(
                contract_path=args.contract,
                network=args.network,
                verify=not args.no_verify,
                run_tests=not args.no_tests
            )
            if args.report:
                scripts.generate_report(args.report, result)
        
        elif args.command == "audit":
            result = await scripts.security_audit(args.directory)
            if args.report:
                scripts.generate_report(args.report, result)
        
        elif args.command == "keys":
            result = await scripts.generate_quantum_keys(
                key_length=args.length,
                protocol=args.protocol
            )
            if args.report:
                scripts.generate_report(args.report, result)
        
        elif args.command == "batch":
            with open(args.config, 'r') as f:
                contracts = json.load(f)
            result = await scripts.batch_deploy(
                contracts=contracts,
                network=args.network
            )
            if args.report:
                scripts.generate_report(args.report, result)
    
    asyncio.run(run())


if __name__ == "__main__":
    main()