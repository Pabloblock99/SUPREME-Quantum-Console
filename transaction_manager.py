"""
Transaction Manager Module - Build, sign, and broadcast transactions
Supports EIP-1559, batching, and transaction monitoring
"""

import asyncio
import json
from typing import Optional, Dict, Any, List, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging
import time

# Web3 imports
try:
    from web3 import Web3
    from eth_account import Account
    from eth_utils import to_checksum_address
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False

logger = logging.getLogger(__name__)


class TransactionStatus(Enum):
    """Transaction status"""
    PENDING = "pending"
    SUBMITTED = "submitted"
    CONFIRMED = "confirmed"
    FAILED = "failed"
    REPLACED = "replaced"


class TransactionType(Enum):
    """Transaction types"""
    TRANSFER = "transfer"
    CONTRACT_CALL = "contract_call"
    CONTRACT_DEPLOY = "contract_deploy"
    TOKEN_TRANSFER = "token_transfer"
    NFT_TRANSFER = "nft_transfer"


@dataclass
class TransactionParams:
    """Transaction parameters"""
    to: Optional[str] = None
    value: int = 0
    data: str = "0x"
    gas_limit: Optional[int] = None
    max_fee_per_gas: Optional[int] = None
    max_priority_fee_per_gas: Optional[int] = None
    gas_price: Optional[int] = None
    nonce: Optional[int] = None
    chain_id: Optional[int] = None
    
    # Token transfer specifics
    token_address: Optional[str] = None
    token_id: Optional[int] = None  # For NFTs
    token_amount: Optional[int] = None


@dataclass
class TransactionReceipt:
    """Transaction receipt with details"""
    transaction_hash: str
    status: TransactionStatus
    block_number: int
    gas_used: int
    effective_gas_price: int
    from_address: str
    to_address: Optional[str]
    contract_address: Optional[str] = None
    logs: List[Dict] = field(default_factory=list)
    transaction_index: int = 0
    
    @property
    def total_gas_cost(self) -> int:
        return self.gas_used * self.effective_gas_price
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "transaction_hash": self.transaction_hash,
            "status": self.status.value,
            "block_number": self.block_number,
            "gas_used": self.gas_used,
            "effective_gas_price": self.effective_gas_price,
            "total_gas_cost": self.total_gas_cost,
            "from_address": self.from_address,
            "to_address": self.to_address,
            "contract_address": self.contract_address,
            "logs": self.logs,
            "transaction_index": self.transaction_index
        }


class TransactionBuilder:
    """
    Build and prepare transactions
    """
    
    # ERC20 function signatures
    ERC20_TRANSFER = "0xa9059cbb"  # transfer(address,uint256)
    ERC20_APPROVE = "0x095ea7b3"  # approve(address,uint256)
    ERC20_TRANSFER_FROM = "0x23b872dd"  # transferFrom(address,address,uint256)
    
    # ERC721 function signatures
    ERC721_SAFE_TRANSFER_FROM = "0x42842e0e"  # safeTransferFrom(address,address,uint256)
    ERC721_APPROVE = "0x095ea7b3"  # approve(address,uint256)
    
    def __init__(self, w3: Web3):
        if not WEB3_AVAILABLE:
            raise ImportError("Web3 is not installed")
        
        self.w3 = w3
    
    def build_transfer(
        self,
        to_address: str,
        value: int,
        nonce: Optional[int] = None,
        gas_limit: Optional[int] = None,
        from_address: Optional[str] = None
    ) -> Dict[str, Any]:
        """Build a simple ETH transfer transaction"""
        tx = {
            "to": to_checksum_address(to_address),
            "value": value,
            "data": "0x",
            "nonce": nonce
        }
        
        if gas_limit:
            tx["gas"] = gas_limit
        elif from_address:
            tx["gas"] = self._estimate_transfer_gas(from_address, to_address, value)
        
        return tx
    
    def build_erc20_transfer(
        self,
        token_address: str,
        to_address: str,
        amount: int,
        decimals: int = 18
    ) -> Dict[str, Any]:
        """Build ERC20 token transfer transaction"""
        # Encode transfer function
        data = self._encode_erc20_transfer(to_address, amount)
        
        return {
            "to": to_checksum_address(token_address),
            "value": 0,
            "data": data
        }
    
    def build_erc20_approve(
        self,
        token_address: str,
        spender_address: str,
        amount: int
    ) -> Dict[str, Any]:
        """Build ERC20 approve transaction"""
        data = self._encode_erc20_approve(spender_address, amount)
        
        return {
            "to": to_checksum_address(token_address),
            "value": 0,
            "data": data
        }
    
    def build_erc721_transfer(
        self,
        nft_address: str,
        from_address: str,
        to_address: str,
        token_id: int
    ) -> Dict[str, Any]:
        """Build ERC721 NFT transfer transaction"""
        data = self._encode_erc721_safe_transfer(from_address, to_address, token_id)
        
        return {
            "to": to_checksum_address(nft_address),
            "value": 0,
            "data": data
        }
    
    def build_contract_call(
        self,
        contract_address: str,
        function_data: str,
        value: int = 0
    ) -> Dict[str, Any]:
        """Build contract interaction transaction"""
        return {
            "to": to_checksum_address(contract_address),
            "value": value,
            "data": function_data if function_data.startswith("0x") else "0x" + function_data
        }
    
    def build_deploy(
        self,
        bytecode: str,
        constructor_args: str = ""
    ) -> Dict[str, Any]:
        """Build contract deployment transaction"""
        data = bytecode
        if constructor_args:
            data = bytecode + constructor_args[2:] if constructor_args.startswith("0x") else bytecode + constructor_args
        
        return {
            "to": None,
            "value": 0,
            "data": data
        }
    
    def add_gas_params(
        self,
        tx: Dict[str, Any],
        max_fee_per_gas: Optional[int] = None,
        max_priority_fee_per_gas: Optional[int] = None,
        gas_price: Optional[int] = None,
        gas_limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """Add gas parameters to transaction"""
        if max_fee_per_gas and max_priority_fee_per_gas:
            # EIP-1559
            tx["maxFeePerGas"] = max_fee_per_gas
            tx["maxPriorityFeePerGas"] = max_priority_fee_per_gas
            tx["type"] = 2
        elif gas_price:
            # Legacy
            tx["gasPrice"] = gas_price
        else:
            # Use current network gas price
            tx["gasPrice"] = self.w3.eth.gas_price
        
        if gas_limit:
            tx["gas"] = gas_limit
        
        return tx
    
    def add_nonce(
        self,
        tx: Dict[str, Any],
        from_address: str
    ) -> Dict[str, Any]:
        """Add nonce to transaction"""
        tx["nonce"] = self.w3.eth.get_transaction_count(from_address)
        return tx
    
    def add_chain_id(
        self,
        tx: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Add chain ID to transaction"""
        tx["chainId"] = self.w3.eth.chain_id
        return tx
    
    def finalize_transaction(
        self,
        tx: Dict[str, Any],
        from_address: str,
        estimate_gas: bool = True
    ) -> Dict[str, Any]:
        """Finalize transaction with all required parameters"""
        # Add chain ID
        tx["chainId"] = self.w3.eth.chain_id
        
        # Add nonce
        if "nonce" not in tx:
            tx["nonce"] = self.w3.eth.get_transaction_count(from_address)
        
        # Estimate gas
        if estimate_gas and "gas" not in tx:
            tx["gas"] = self._estimate_gas(tx)
        
        # Add gas params if not present
        if "gasPrice" not in tx and "maxFeePerGas" not in tx:
            self._add_current_gas_params(tx)
        
        return tx
    
    def _encode_erc20_transfer(self, to: str, amount: int) -> str:
        """Encode ERC20 transfer function"""
        # transfer(address,uint256)
        padded_address = to_checksum_address(to)[2:].lower().zfill(64)
        padded_amount = hex(amount)[2:].zfill(64)
        return self.ERC20_TRANSFER + padded_address + padded_amount
    
    def _encode_erc20_approve(self, spender: str, amount: int) -> str:
        """Encode ERC20 approve function"""
        padded_address = to_checksum_address(spender)[2:].lower().zfill(64)
        padded_amount = hex(amount)[2:].zfill(64)
        return self.ERC20_APPROVE + padded_address + padded_amount
    
    def _encode_erc721_safe_transfer(self, from_addr: str, to_addr: str, token_id: int) -> str:
        """Encode ERC721 safeTransferFrom function"""
        padded_from = to_checksum_address(from_addr)[2:].lower().zfill(64)
        padded_to = to_checksum_address(to_addr)[2:].lower().zfill(64)
        padded_token_id = hex(token_id)[2:].zfill(64)
        return self.ERC721_SAFE_TRANSFER_FROM + padded_from + padded_to + padded_token_id
    
    def _estimate_gas(self, tx: Dict[str, Any]) -> int:
        """Estimate gas for transaction"""
        try:
            estimated = self.w3.eth.estimate_gas(tx)
            return int(estimated * 1.2)  # Add 20% buffer
        except Exception as e:
            logger.warning(f"Gas estimation failed: {e}")
            return 100000  # Default fallback
    
    def _estimate_transfer_gas(self, from_addr: str, to_addr: str, value: int) -> int:
        """Estimate gas for simple transfer"""
        try:
            return self.w3.eth.estimate_gas({
                "from": from_addr,
                "to": to_addr,
                "value": value
            })
        except Exception:
            return 21000  # Standard transfer gas
    
    def _add_current_gas_params(self, tx: Dict[str, Any]) -> None:
        """Add current gas parameters"""
        try:
            block = self.w3.eth.get_block('latest')
            base_fee = block.get('baseFeePerGas', self.w3.eth.gas_price // 2)
            
            if base_fee:
                # EIP-1559
                priority_fee = self.w3.eth.max_priority_fee
                max_fee = base_fee * 2 + priority_fee
                
                tx["maxFeePerGas"] = max_fee
                tx["maxPriorityFeePerGas"] = priority_fee
                tx["type"] = 2
            else:
                tx["gasPrice"] = self.w3.eth.gas_price
        except Exception:
            tx["gasPrice"] = self.w3.eth.gas_price


class TransactionManager:
    """
    Manage transaction lifecycle: build, sign, broadcast, monitor
    """
    
    def __init__(self, w3: Web3):
        if not WEB3_AVAILABLE:
            raise ImportError("Web3 is not installed")
        
        self.w3 = w3
        self.builder = TransactionBuilder(w3)
        self._pending_transactions: Dict[str, Dict] = {}
    
    def build_transaction(
        self,
        params: TransactionParams,
        from_address: str
    ) -> Dict[str, Any]:
        """Build transaction from parameters"""
        if params.token_address:
            # Token transfer
            tx = self.builder.build_erc20_transfer(
                params.token_address,
                params.to,
                params.token_amount or 0
            )
        elif params.to:
            # Regular transfer or contract call
            tx = {
                "to": to_checksum_address(params.to),
                "value": params.value,
                "data": params.data
            }
        else:
            # Deployment
            tx = self.builder.build_deploy(params.data)
        
        # Add gas parameters
        tx = self.builder.add_gas_params(
            tx,
            max_fee_per_gas=params.max_fee_per_gas,
            max_priority_fee_per_gas=params.max_priority_fee_per_gas,
            gas_price=params.gas_price,
            gas_limit=params.gas_limit
        )
        
        # Finalize
        tx = self.builder.finalize_transaction(tx, from_address)
        
        return tx
    
    def sign_transaction(
        self,
        tx: Dict[str, Any],
        private_key: str
    ) -> str:
        """Sign transaction with private key"""
        account = Account.from_key(private_key)
        signed = account.sign_transaction(tx)
        return signed.rawTransaction.hex()
    
    def broadcast_transaction(
        self,
        raw_tx: str
    ) -> str:
        """Broadcast signed transaction"""
        tx_hash = self.w3.eth.send_raw_transaction(bytes.fromhex(raw_tx[2:] if raw_tx.startswith("0x") else raw_tx))
        return tx_hash.hex()
    
    def send_transaction(
        self,
        params: TransactionParams,
        from_address: str,
        private_key: str
    ) -> str:
        """Build, sign, and broadcast transaction in one call"""
        # Build
        tx = self.build_transaction(params, from_address)
        
        # Sign
        raw_tx = self.sign_transaction(tx, private_key)
        
        # Broadcast
        tx_hash = self.broadcast_transaction(raw_tx)
        
        # Track
        self._pending_transactions[tx_hash] = {
            "tx": tx,
            "from": from_address,
            "submitted_at": time.time()
        }
        
        return tx_hash
    
    def wait_for_confirmation(
        self,
        tx_hash: str,
        timeout: int = 120,
        confirmations: int = 1
    ) -> TransactionReceipt:
        """Wait for transaction confirmation"""
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
        
        status = TransactionStatus.CONFIRMED if receipt["status"] == 1 else TransactionStatus.FAILED
        
        # Wait for additional confirmations
        if confirmations > 1 and status == TransactionStatus.CONFIRMED:
            tx_block = receipt["blockNumber"]
            while True:
                current_block = self.w3.eth.block_number
                if current_block - tx_block >= confirmations - 1:
                    break
                time.sleep(2)
        
        # Remove from pending
        if tx_hash in self._pending_transactions:
            del self._pending_transactions[tx_hash]
        
        return TransactionReceipt(
            transaction_hash=tx_hash,
            status=status,
            block_number=receipt["blockNumber"],
            gas_used=receipt["gasUsed"],
            effective_gas_price=receipt.get("effectiveGasPrice", receipt.get("gasPrice", 0)),
            from_address=receipt["from"],
            to_address=receipt.get("to"),
            contract_address=receipt.get("contractAddress"),
            logs=[dict(log) for log in receipt.get("logs", [])],
            transaction_index=receipt.get("transactionIndex", 0)
        )
    
    def get_transaction_status(self, tx_hash: str) -> TransactionStatus:
        """Get transaction status"""
        try:
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            return TransactionStatus.CONFIRMED if receipt["status"] == 1 else TransactionStatus.FAILED
        except Exception:
            # Transaction not yet mined
            try:
                tx = self.w3.eth.get_transaction(tx_hash)
                if tx:
                    return TransactionStatus.PENDING
            except Exception:
                pass
        
        return TransactionStatus.PENDING if tx_hash in self._pending_transactions else TransactionStatus.FAILED
    
    def get_transaction_details(self, tx_hash: str) -> Dict[str, Any]:
        """Get full transaction details"""
        tx = dict(self.w3.eth.get_transaction(tx_hash))
        receipt = dict(self.w3.eth.get_transaction_receipt(tx_hash))
        
        return {
            "transaction": tx,
            "receipt": receipt
        }
    
    def estimate_transaction_cost(
        self,
        params: TransactionParams,
        from_address: str
    ) -> Dict[str, int]:
        """Estimate total transaction cost"""
        tx = self.build_transaction(params, from_address)
        
        gas_limit = tx.get("gas", 100000)
        gas_price = tx.get("maxFeePerGas") or tx.get("gasPrice") or self.w3.eth.gas_price
        
        return {
            "gas_limit": gas_limit,
            "gas_price": gas_price,
            "max_cost": gas_limit * gas_price,
            "value": params.value,
            "total_max_cost": gas_limit * gas_price + params.value
        }
    
    def speed_up_transaction(
        self,
        tx_hash: str,
        private_key: str,
        gas_multiplier: float = 1.2
    ) -> str:
        """Speed up a pending transaction by increasing gas price"""
        tx = dict(self.w3.eth.get_transaction(tx_hash))
        
        # Increase gas price
        if "maxFeePerGas" in tx:
            tx["maxFeePerGas"] = int(tx["maxFeePerGas"] * gas_multiplier)
            tx["maxPriorityFeePerGas"] = int(tx["maxPriorityFeePerGas"] * gas_multiplier)
        else:
            tx["gasPrice"] = int(tx["gasPrice"] * gas_multiplier)
        
        # Same nonce to replace
        # Sign and broadcast
        raw_tx = self.sign_transaction(tx, private_key)
        new_tx_hash = self.broadcast_transaction(raw_tx)
        
        # Mark old as replaced
        if tx_hash in self._pending_transactions:
            self._pending_transactions[tx_hash]["status"] = TransactionStatus.REPLACED
            self._pending_transactions[new_tx_hash] = self._pending_transactions[tx_hash]
        
        return new_tx_hash
    
    def cancel_transaction(
        self,
        nonce: int,
        from_address: str,
        private_key: str
    ) -> str:
        """Cancel a pending transaction by sending 0 to self"""
        tx = {
            "from": from_address,
            "to": from_address,
            "value": 0,
            "data": "0x",
            "nonce": nonce
        }
        
        tx = self.builder.finalize_transaction(tx, from_address)
        raw_tx = self.sign_transaction(tx, private_key)
        
        return self.broadcast_transaction(raw_tx)
    
    async def batch_transactions(
        self,
        transactions: List[Dict[str, Any]],
        from_address: str,
        private_key: str
    ) -> List[str]:
        """Send multiple transactions sequentially"""
        tx_hashes = []
        
        for tx_params in transactions:
            params = TransactionParams(**tx_params)
            tx_hash = self.send_transaction(params, from_address, private_key)
            tx_hashes.append(tx_hash)
            
            # Wait a bit between transactions
            await asyncio.sleep(1)
        
        return tx_hashes
    
    def get_pending_transactions(self) -> List[Dict[str, Any]]:
        """Get list of pending transactions"""
        return [
            {
                "tx_hash": tx_hash,
                **data
            }
            for tx_hash, data in self._pending_transactions.items()
        ]
    
    def monitor_transaction(
        self,
        tx_hash: str,
        callback=None
    ) -> TransactionReceipt:
        """Monitor transaction and optionally call callback on completion"""
        receipt = self.wait_for_confirmation(tx_hash)
        
        if callback:
            callback(receipt)
        
        return receipt
    
    def format_eth(self, value: int) -> str:
        """Format wei to ETH"""
        return str(self.w3.from_wei(value, 'ether')) + " ETH"
    
    def format_gwei(self, value: int) -> str:
        """Format wei to Gwei"""
        return str(self.w3.from_wei(value, 'gwei')) + " Gwei"