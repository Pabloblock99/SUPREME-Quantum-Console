"""
Contract Testing Module - Specialized testing for smart contracts
Supports gas profiling, event testing, and contract state verification
"""

import asyncio
from typing import Optional, Dict, Any, List, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import json
import logging

try:
    from web3 import Web3
    from eth_utils import to_checksum_address
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False

logger = logging.getLogger(__name__)


class TokenType(Enum):
    """Token types for testing"""
    ERC20 = "erc20"
    ERC721 = "erc721"
    ERC1155 = "erc1155"


@dataclass
class GasUsage:
    """Gas usage details"""
    function_name: str
    gas_used: int
    gas_price: int
    eth_cost: float
    usd_cost: float = 0.0
    
    @property
    def total_cost_wei(self) -> int:
        return self.gas_used * self.gas_price


@dataclass
class GasReport:
    """Complete gas report for a test run"""
    contract_name: str
    network: str
    gas_price_gwei: float
    eth_price_usd: float = 0.0
    functions: List[GasUsage] = field(default_factory=list)
    
    @property
    def total_gas(self) -> int:
        return sum(f.gas_used for f in self.functions)
    
    @property
    def average_gas(self) -> float:
        if not self.functions:
            return 0.0
        return self.total_gas / len(self.functions)
    
    def get_function_gas(self, name: str) -> Optional[GasUsage]:
        for usage in self.functions:
            if usage.function_name == name:
                return usage
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_name": self.contract_name,
            "network": self.network,
            "gas_price_gwei": self.gas_price_gwei,
            "eth_price_usd": self.eth_price_usd,
            "total_gas": self.total_gas,
            "average_gas": self.average_gas,
            "functions": [
                {
                    "function": f.function_name,
                    "gas_used": f.gas_used,
                    "eth_cost": f.eth_cost,
                    "usd_cost": f.usd_cost
                }
                for f in self.functions
            ]
        }


class GasReporter:
    """
    Track and report gas usage for contract interactions
    """
    
    def __init__(self, w3: Web3, eth_price_usd: float = 0.0):
        if not WEB3_AVAILABLE:
            raise ImportError("Web3 is not installed")
        
        self.w3 = w3
        self.eth_price_usd = eth_price_usd
        self._gas_reports: Dict[str, GasReport] = {}
    
    def start_report(self, contract_name: str, network: str = "mainnet") -> None:
        """Start a new gas report"""
        gas_price = self.w3.eth.gas_price
        gas_price_gwei = self.w3.from_wei(gas_price, 'gwei')
        
        self._gas_reports[contract_name] = GasReport(
            contract_name=contract_name,
            network=network,
            gas_price_gwei=gas_price_gwei,
            eth_price_usd=self.eth_price_usd
        )
    
    def record_transaction(
        self,
        contract_name: str,
        function_name: str,
        tx_hash: str
    ) -> GasUsage:
        """Record gas usage for a transaction"""
        receipt = self.w3.eth.get_transaction_receipt(tx_hash)
        tx = self.w3.eth.get_transaction(tx_hash)
        
        gas_used = receipt["gasUsed"]
        gas_price = tx.get("gasPrice", receipt.get("effectiveGasPrice", 0))
        eth_cost = float(self.w3.from_wei(gas_used * gas_price, 'ether'))
        usd_cost = eth_cost * self.eth_price_usd
        
        usage = GasUsage(
            function_name=function_name,
            gas_used=gas_used,
            gas_price=gas_price,
            eth_cost=eth_cost,
            usd_cost=usd_cost
        )
        
        if contract_name in self._gas_reports:
            self._gas_reports[contract_name].functions.append(usage)
        
        return usage
    
    def get_report(self, contract_name: str) -> Optional[GasReport]:
        """Get gas report for a contract"""
        return self._gas_reports.get(contract_name)
    
    def compare_gas(
        self,
        contract_name: str,
        baseline: Dict[str, int]
    ) -> Dict[str, Dict[str, int]]:
        """Compare current gas usage to baseline"""
        report = self.get_report(contract_name)
        if not report:
            return {}
        
        comparison = {}
        for usage in report.functions:
            baseline_gas = baseline.get(usage.function_name)
            if baseline_gas:
                diff = usage.gas_used - baseline_gas
                pct_change = (diff / baseline_gas) * 100 if baseline_gas > 0 else 0
                comparison[usage.function_name] = {
                    "current": usage.gas_used,
                    "baseline": baseline_gas,
                    "diff": diff,
                    "pct_change": pct_change
                }
        
        return comparison
    
    def print_report(self, contract_name: str) -> None:
        """Print gas report to console"""
        report = self.get_report(contract_name)
        if not report:
            print(f"No gas report found for {contract_name}")
            return
        
        print(f"\n{'='*70}")
        print(f"Gas Report: {report.contract_name}")
        print(f"Network: {report.network} | Gas Price: {report.gas_price_gwei:.2f} Gwei")
        print(f"{'='*70}")
        print(f"{'Function':<30} {'Gas Used':>12} {'ETH Cost':>12}")
        print(f"{'-'*70}")
        
        for usage in report.functions:
            print(f"{usage.function_name:<30} {usage.gas_used:>12,} {usage.eth_cost:>12.6f}")
        
        print(f"{'-'*70}")
        print(f"{'Total':<30} {report.total_gas:>12,}")
        print(f"{'Average':<30} {report.average_gas:>12,.0f}")
        print(f"{'='*70}\n")


class ContractTester:
    """
    Specialized testing utilities for smart contracts
    """
    
    # Common ERC20 ABI fragments
    ERC20_ABI = [
        {"name": "name", "type": "function", "inputs": [], "outputs": [{"name": "", "type": "string"}]},
        {"name": "symbol", "type": "function", "inputs": [], "outputs": [{"name": "", "type": "string"}]},
        {"name": "decimals", "type": "function", "inputs": [], "outputs": [{"name": "", "type": "uint8"}]},
        {"name": "totalSupply", "type": "function", "inputs": [], "outputs": [{"name": "", "type": "uint256"}]},
        {"name": "balanceOf", "type": "function", "inputs": [{"name": "account", "type": "address"}], "outputs": [{"name": "", "type": "uint256"}]},
        {"name": "transfer", "type": "function", "inputs": [{"name": "to", "type": "address"}, {"name": "amount", "type": "uint256"}], "outputs": [{"name": "", "type": "bool"}]},
        {"name": "approve", "type": "function", "inputs": [{"name": "spender", "type": "address"}, {"name": "amount", "type": "uint256"}], "outputs": [{"name": "", "type": "bool"}]},
        {"name": "allowance", "type": "function", "inputs": [{"name": "owner", "type": "address"}, {"name": "spender", "type": "address"}], "outputs": [{"name": "", "type": "uint256"}]},
        {"name": "Transfer", "type": "event", "inputs": [{"name": "from", "type": "address", "indexed": True}, {"name": "to", "type": "address", "indexed": True}, {"name": "value", "type": "uint256", "indexed": False}]},
        {"name": "Approval", "type": "event", "inputs": [{"name": "owner", "type": "address", "indexed": True}, {"name": "spender", "type": "address", "indexed": True}, {"name": "value", "type": "uint256", "indexed": False}]}
    ]
    
    ERC721_ABI = [
        {"name": "name", "type": "function", "inputs": [], "outputs": [{"name": "", "type": "string"}]},
        {"name": "symbol", "type": "function", "inputs": [], "outputs": [{"name": "", "type": "string"}]},
        {"name": "balanceOf", "type": "function", "inputs": [{"name": "owner", "type": "address"}], "outputs": [{"name": "", "type": "uint256"}]},
        {"name": "ownerOf", "type": "function", "inputs": [{"name": "tokenId", "type": "uint256"}], "outputs": [{"name": "", "type": "address"}]},
        {"name": "safeTransferFrom", "type": "function", "inputs": [{"name": "from", "type": "address"}, {"name": "to", "type": "address"}, {"name": "tokenId", "type": "uint256"}], "outputs": []},
        {"name": "approve", "type": "function", "inputs": [{"name": "to", "type": "address"}, {"name": "tokenId", "type": "uint256"}], "outputs": []},
        {"name": "Transfer", "type": "event", "inputs": [{"name": "from", "type": "address", "indexed": True}, {"name": "to", "type": "address", "indexed": True}, {"name": "tokenId", "type": "uint256", "indexed": True}]},
        {"name": "Approval", "type": "event", "inputs": [{"name": "owner", "type": "address", "indexed": True}, {"name": "approved", "type": "address", "indexed": True}, {"name": "tokenId", "type": "uint256", "indexed": True}]}
    ]
    
    def __init__(self, w3: Web3):
        if not WEB3_AVAILABLE:
            raise ImportError("Web3 is not installed")
        
        self.w3 = w3
        self.gas_reporter = GasReporter(w3)
    
    def get_contract(self, address: str, abi: List[Dict] = None, token_type: TokenType = None) -> Any:
        """Get contract instance with appropriate ABI"""
        if abi:
            return self.w3.eth.contract(address=to_checksum_address(address), abi=abi)
        
        if token_type == TokenType.ERC20:
            return self.w3.eth.contract(address=to_checksum_address(address), abi=self.ERC20_ABI)
        elif token_type == TokenType.ERC721:
            return self.w3.eth.contract(address=to_checksum_address(address), abi=self.ERC721_ABI)
        
        raise ValueError("Either abi or token_type must be provided")
    
    # ==========================================
    # ERC20 Testing Utilities
    # ==========================================
    
    def test_erc20_compliance(
        self,
        token_address: str,
        name: str = None,
        symbol: str = None,
        decimals: int = None
    ) -> Dict[str, Any]:
        """Test ERC20 token compliance"""
        contract = self.get_contract(token_address, token_type=TokenType.ERC20)
        results = {}
        
        # Test name
        try:
            token_name = contract.functions.name().call()
            results["name"] = {"value": token_name, "pass": True}
            if name:
                results["name"]["expected"] = name
                results["name"]["pass"] = token_name == name
        except Exception as e:
            results["name"] = {"error": str(e), "pass": False}
        
        # Test symbol
        try:
            token_symbol = contract.functions.symbol().call()
            results["symbol"] = {"value": token_symbol, "pass": True}
            if symbol:
                results["symbol"]["expected"] = symbol
                results["symbol"]["pass"] = token_symbol == symbol
        except Exception as e:
            results["symbol"] = {"error": str(e), "pass": False}
        
        # Test decimals
        try:
            token_decimals = contract.functions.decimals().call()
            results["decimals"] = {"value": token_decimals, "pass": True}
            if decimals is not None:
                results["decimals"]["expected"] = decimals
                results["decimals"]["pass"] = token_decimals == decimals
        except Exception as e:
            results["decimals"] = {"error": str(e), "pass": False}
        
        # Test totalSupply
        try:
            supply = contract.functions.totalSupply().call()
            results["totalSupply"] = {"value": supply, "pass": supply >= 0}
        except Exception as e:
            results["totalSupply"] = {"error": str(e), "pass": False}
        
        # Test balanceOf
        try:
            # Test with zero address
            balance = contract.functions.balanceOf("0x0000000000000000000000000000000000000000").call()
            results["balanceOf"] = {"value": balance, "pass": True}
        except Exception as e:
            results["balanceOf"] = {"error": str(e), "pass": False}
        
        return {
            "address": token_address,
            "compliant": all(r.get("pass", False) for r in results.values()),
            "results": results
        }
    
    def test_erc20_transfer(
        self,
        token_address: str,
        from_address: str,
        to_address: str,
        amount: int,
        private_key: str
    ) -> Dict[str, Any]:
        """Test ERC20 transfer function"""
        from eth_account import Account
        
        contract = self.get_contract(token_address, token_type=TokenType.ERC20)
        results = {}
        
        # Get initial balances
        initial_from = contract.functions.balanceOf(from_address).call()
        initial_to = contract.functions.balanceOf(to_address).call()
        
        results["initial_from_balance"] = initial_from
        results["initial_to_balance"] = initial_to
        
        # Build transfer transaction
        nonce = self.w3.eth.get_transaction_count(from_address)
        tx = contract.functions.transfer(to_address, amount).build_transaction({
            "from": from_address,
            "nonce": nonce
        })
        
        # Sign and send
        account = Account.from_key(private_key)
        signed = account.sign_transaction(tx)
        tx_hash = self.w3.eth.send_raw_transaction(signed.rawTransaction)
        
        # Wait for receipt
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        
        results["tx_hash"] = tx_hash.hex()
        results["success"] = receipt["status"] == 1
        results["gas_used"] = receipt["gasUsed"]
        
        # Check final balances
        final_from = contract.functions.balanceOf(from_address).call()
        final_to = contract.functions.balanceOf(to_address).call()
        
        results["final_from_balance"] = final_from
        results["final_to_balance"] = final_to
        results["from_balance_changed"] = initial_from - final_from == amount
        results["to_balance_changed"] = final_to - initial_to == amount
        
        # Check Transfer event
        transfer_event = contract.events.Transfer()
        logs = transfer_event.process_receipt(receipt)
        
        results["transfer_event"] = len(logs) > 0
        if logs:
            results["transfer_event_data"] = {
                "from": logs[0]["args"]["from"],
                "to": logs[0]["args"]["to"],
                "value": logs[0]["args"]["value"]
            }
        
        return results
    
    # ==========================================
    # ERC721 Testing Utilities
    # ==========================================
    
    def test_erc721_ownership(
        self,
        nft_address: str,
        token_id: int,
        expected_owner: str = None
    ) -> Dict[str, Any]:
        """Test ERC721 ownership"""
        contract = self.get_contract(nft_address, token_type=TokenType.ERC721)
        
        try:
            owner = contract.functions.ownerOf(token_id).call()
            result = {
                "token_id": token_id,
                "owner": owner,
                "success": True
            }
            
            if expected_owner:
                result["expected_owner"] = expected_owner
                result["is_correct_owner"] = owner.lower() == expected_owner.lower()
            
            return result
        except Exception as e:
            return {
                "token_id": token_id,
                "error": str(e),
                "success": False
            }
    
    # ==========================================
    # Event Testing
    # ==========================================
    
    def get_event_logs(
        self,
        contract_address: str,
        event_name: str,
        abi: List[Dict],
        from_block: int = 0,
        to_block: Union[int, str] = 'latest'
    ) -> List[Dict]:
        """Get logs for a specific event"""
        contract = self.w3.eth.contract(address=to_checksum_address(contract_address), abi=abi)
        event = getattr(contract.events, event_name)
        
        logs = event.get_logs(from_block=from_block, to_block=to_block)
        return [dict(log) for log in logs]
    
    def verify_event(
        self,
        tx_receipt: Dict,
        contract_address: str,
        event_name: str,
        expected_args: Dict[str, Any],
        abi: List[Dict]
    ) -> Dict[str, Any]:
        """Verify event was emitted with expected parameters"""
        contract = self.w3.eth.contract(address=to_checksum_address(contract_address), abi=abi)
        event = getattr(contract.events, event_name)
        
        logs = event.process_receipt(tx_receipt)
        
        if not logs:
            return {
                "found": False,
                "error": f"No {event_name} event found"
            }
        
        event_args = dict(logs[0]["args"])
        results = {
            "found": True,
            "event_args": event_args,
            "checks": {}
        }
        
        for key, expected_value in expected_args.items():
            actual_value = event_args.get(key)
            results["checks"][key] = {
                "expected": expected_value,
                "actual": actual_value,
                "match": actual_value == expected_value
            }
        
        results["all_match"] = all(c["match"] for c in results["checks"].values())
        
        return results
    
    # ==========================================
    # State Verification
    # ==========================================
    
    def verify_storage_slot(
        self,
        contract_address: str,
        slot: int,
        expected_value: bytes
    ) -> Dict[str, Any]:
        """Verify storage slot value"""
        actual_value = self.w3.eth.get_storage_at(contract_address, slot)
        
        return {
            "slot": slot,
            "expected": expected_value.hex(),
            "actual": actual_value.hex(),
            "match": actual_value == expected_value
        }
    
    def verify_balance(
        self,
        address: str,
        expected_balance: int
    ) -> Dict[str, Any]:
        """Verify ETH balance"""
        actual_balance = self.w3.eth.get_balance(address)
        
        return {
            "address": address,
            "expected": expected_balance,
            "actual": actual_balance,
            "match": actual_balance == expected_balance
        }
    
    # ==========================================
    # Revert Testing
    # ==========================================
    
    def expect_revert(
        self,
        contract_call: Any,
        revert_reason: str = None
    ) -> Dict[str, Any]:
        """Test that a call reverts"""
        try:
            result = contract_call.call()
            return {
                "reverted": False,
                "error": "Expected revert but call succeeded"
            }
        except Exception as e:
            error_str = str(e)
            reverted = "revert" in error_str.lower() or "execution reverted" in error_str.lower()
            
            result = {
                "reverted": reverted,
                "error": error_str
            }
            
            if revert_reason and reverted:
                result["reason_match"] = revert_reason.lower() in error_str.lower()
            
            return result
    
    # ==========================================
    # Snapshot Testing
    # ==========================================
    
    def take_snapshot(self) -> int:
        """Take a blockchain snapshot"""
        return self.w3.provider.make_request("evm_snapshot", [])["result"]
    
    def revert_to_snapshot(self, snapshot_id: int) -> bool:
        """Revert to a blockchain snapshot"""
        result = self.w3.provider.make_request("evm_revert", [snapshot_id])
        return result.get("result", False)
    
    def mine_blocks(self, num_blocks: int = 1) -> None:
        """Mine a number of blocks"""
        for _ in range(num_blocks):
            self.w3.provider.make_request("evm_mine", [])
    
    def set_time(self, timestamp: int) -> None:
        """Set blockchain timestamp"""
        self.w3.provider.make_request("evm_setNextBlockTimestamp", [timestamp])
    
    def increase_time(self, seconds: int) -> None:
        """Increase blockchain time"""
        self.w3.provider.make_request("evm_increaseTime", [seconds])