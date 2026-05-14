"""
Web3 Core Module - Main blockchain interaction interface
Supports multiple networks: Ethereum, Polygon, Arbitrum, etc.
"""

import asyncio
from typing import Optional, Dict, Any, List, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
import json

# Web3 imports
try:
    from web3 import Web3, AsyncWeb3
    from web3.providers import HTTPProvider, WebSocketProvider
    from web3.providers.async_rpc import AsyncHTTPProvider
    from web3.middleware import geth_poa_middleware
    from eth_account import Account
    from eth_utils import to_checksum_address
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False

logger = logging.getLogger(__name__)


class NetworkType(Enum):
    """Supported network types"""
    MAINNET = "mainnet"
    TESTNET = "testnet"
    LOCAL = "local"


class Chain(Enum):
    """Supported blockchain networks"""
    ETHEREUM = 1
    SEPOLIA = 11155111
    GOERLI = 5
    POLYGON = 137
    MUMBAI = 80001
    ARBITRUM = 42161
    ARBITRUM_SEPOLIA = 421614
    OPTIMISM = 10
    OPTIMISM_SEPOLIA = 11155420
    BASE = 8453
    BASE_SEPOLIA = 84532
    LOCAL = 31337


@dataclass
class NetworkConfig:
    """Network configuration"""
    name: str
    chain_id: int
    rpc_url: str
    explorer_url: Optional[str] = None
    currency: str = "ETH"
    decimals: int = 18
    is_testnet: bool = False
    gas_multiplier: float = 1.0
    
    @classmethod
    def ethereum_mainnet(cls, rpc_url: str) -> 'NetworkConfig':
        return cls(
            name="Ethereum",
            chain_id=Chain.ETHEREUM.value,
            rpc_url=rpc_url,
            explorer_url="https://etherscan.io",
            currency="ETH"
        )
    
    @classmethod
    def sepolia(cls, rpc_url: str) -> 'NetworkConfig':
        return cls(
            name="Sepolia",
            chain_id=Chain.SEPOLIA.value,
            rpc_url=rpc_url,
            explorer_url="https://sepolia.etherscan.io",
            currency="ETH",
            is_testnet=True
        )
    
    @classmethod
    def polygon_mainnet(cls, rpc_url: str) -> 'NetworkConfig':
        return cls(
            name="Polygon",
            chain_id=Chain.POLYGON.value,
            rpc_url=rpc_url,
            explorer_url="https://polygonscan.com",
            currency="MATIC"
        )
    
    @classmethod
    def arbitrum_mainnet(cls, rpc_url: str) -> 'NetworkConfig':
        return cls(
            name="Arbitrum",
            chain_id=Chain.ARBITRUM.value,
            rpc_url=rpc_url,
            explorer_url="https://arbiscan.io",
            currency="ETH"
        )
    
    @classmethod
    def local(cls, port: int = 8545) -> 'NetworkConfig':
        return cls(
            name="Local",
            chain_id=Chain.LOCAL.value,
            rpc_url=f"http://127.0.0.1:{port}",
            currency="ETH",
            is_testnet=True
        )


@dataclass
class BlockInfo:
    """Block information container"""
    number: int
    hash: str
    timestamp: int
    gas_limit: int
    gas_used: int
    base_fee: int
    transactions: List[str]
    miner: str
    difficulty: int
    total_difficulty: int
    size: int
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'BlockInfo':
        return cls(
            number=data.get('number', 0),
            hash=data.get('hash', '').hex() if isinstance(data.get('hash'), bytes) else data.get('hash', ''),
            timestamp=data.get('timestamp', 0),
            gas_limit=data.get('gasLimit', 0),
            gas_used=data.get('gasUsed', 0),
            base_fee=data.get('baseFeePerGas', 0),
            transactions=[tx.hex() if isinstance(tx, bytes) else tx for tx in data.get('transactions', [])],
            miner=data.get('miner', ''),
            difficulty=data.get('difficulty', 0),
            total_difficulty=data.get('totalDifficulty', 0),
            size=data.get('size', 0)
        )


@dataclass
class GasPrice:
    """Gas price information"""
    slow: int
    standard: int
    fast: int
    base_fee: int
    priority_fee: int
    
    @property
    def max_fee(self) -> int:
        return self.base_fee * 2 + self.priority_fee


class Web3Manager:
    """
    Main Web3 interface for blockchain interactions
    Supports both synchronous and asynchronous operations
    """
    
    def __init__(self, config: Optional[NetworkConfig] = None):
        if not WEB3_AVAILABLE:
            raise ImportError("Web3 is not installed. Run: pip install web3")
        
        self.config = config or NetworkConfig.local()
        self._w3: Optional[Web3] = None
        self._async_w3: Optional[AsyncWeb3] = None
        self._connected = False
    
    def connect(self) -> bool:
        """Connect to the blockchain network"""
        try:
            provider = HTTPProvider(self.config.rpc_url)
            self._w3 = Web3(provider)
            
            # Add POA middleware for some networks
            if self.config.chain_id in [Chain.POLYGON.value, Chain.ARBITRUM.value, Chain.BASE.value]:
                self._w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            
            self._connected = self._w3.is_connected()
            return self._connected
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False
    
    async def async_connect(self) -> bool:
        """Asynchronously connect to the blockchain"""
        try:
            self._async_w3 = AsyncWeb3(AsyncHTTPProvider(self.config.rpc_url))
            self._connected = await self._async_w3.is_connected()
            return self._connected
        except Exception as e:
            logger.error(f"Failed to async connect: {e}")
            return False
    
    @property
    def w3(self) -> Web3:
        if self._w3 is None:
            self.connect()
        return self._w3
    
    @property
    def async_w3(self) -> AsyncWeb3:
        if self._async_w3 is None:
            asyncio.run(self.async_connect())
        return self._async_w3
    
    @property
    def is_connected(self) -> bool:
        return self._connected
    
    def get_block_number(self) -> int:
        """Get current block number"""
        return self.w3.eth.block_number
    
    def get_block(self, block_number: Union[int, str] = 'latest') -> BlockInfo:
        """Get block information"""
        if block_number == 'latest':
            block = self.w3.eth.get_block('latest')
        else:
            block = self.w3.eth.get_block(block_number)
        return BlockInfo.from_dict(dict(block))
    
    async def get_block_async(self, block_number: Union[int, str] = 'latest') -> BlockInfo:
        """Asynchronously get block information"""
        if block_number == 'latest':
            block = await self.async_w3.eth.get_block('latest')
        else:
            block = await self.async_w3.eth.get_block(block_number)
        return BlockInfo.from_dict(dict(block))
    
    def get_gas_price(self) -> GasPrice:
        """Get current gas prices"""
        base_gas = self.w3.eth.gas_price
        
        # Estimate different speed levels
        slow = int(base_gas * 0.8)
        standard = base_gas
        fast = int(base_gas * 1.2)
        
        # Try to get EIP-1559 fees
        try:
            block = self.w3.eth.get_block('latest')
            base_fee = block.get('baseFeePerGas', base_gas // 2)
            priority_fee = self.w3.eth.max_priority_fee
            
            return GasPrice(
                slow=slow,
                standard=standard,
                fast=fast,
                base_fee=base_fee,
                priority_fee=priority_fee
            )
        except Exception:
            return GasPrice(
                slow=slow,
                standard=standard,
                fast=fast,
                base_fee=base_gas // 2,
                priority_fee=base_gas // 10
            )
    
    def get_balance(self, address: str) -> int:
        """Get account balance in wei"""
        return self.w3.eth.get_balance(to_checksum_address(address))
    
    def get_balance_eth(self, address: str) -> float:
        """Get account balance in ETH"""
        balance_wei = self.get_balance(address)
        return self.w3.from_wei(balance_wei, 'ether')
    
    def get_transaction_count(self, address: str) -> int:
        """Get transaction count (nonce) for an address"""
        return self.w3.eth.get_transaction_count(to_checksum_address(address))
    
    def get_chain_id(self) -> int:
        """Get current chain ID"""
        return self.w3.eth.chain_id
    
    def is_valid_address(self, address: str) -> bool:
        """Check if an address is valid"""
        return self.w3.is_address(address)
    
    def to_checksum_address(self, address: str) -> str:
        """Convert address to checksum format"""
        return to_checksum_address(address)
    
    def get_transaction(self, tx_hash: str) -> Dict[str, Any]:
        """Get transaction by hash"""
        return dict(self.w3.eth.get_transaction(tx_hash))
    
    def get_transaction_receipt(self, tx_hash: str) -> Dict[str, Any]:
        """Get transaction receipt"""
        return dict(self.w3.eth.get_transaction_receipt(tx_hash))
    
    def wait_for_transaction(self, tx_hash: str, timeout: int = 120) -> Dict[str, Any]:
        """Wait for transaction confirmation"""
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
        return dict(receipt)
    
    async def wait_for_transaction_async(
        self,
        tx_hash: str,
        timeout: int = 120
    ) -> Dict[str, Any]:
        """Asynchronously wait for transaction confirmation"""
        receipt = await self.async_w3.eth.wait_for_transaction_receipt(tx_hash, timeout=timeout)
        return dict(receipt)
    
    def estimate_gas(self, transaction: Dict[str, Any]) -> int:
        """Estimate gas for a transaction"""
        return self.w3.eth.estimate_gas(transaction)
    
    def encode_contract_data(
        self,
        abi: List[Dict],
        function_name: str,
        *args
    ) -> str:
        """Encode contract function data"""
        contract = self.w3.eth.contract(abi=abi)
        function = contract.functions[function_name]
        return function(*args)._encode_data_in_transaction()
    
    def decode_contract_data(
        self,
        abi: List[Dict],
        function_name: str,
        data: str
    ) -> Any:
        """Decode contract function data"""
        contract = self.w3.eth.contract(abi=abi)
        function = contract.functions[function_name]
        return self.w3.codec.decode(function.selector, data)
    
    def get_contract(self, address: str, abi: List[Dict]) -> Any:
        """Get contract instance"""
        return self.w3.eth.contract(
            address=to_checksum_address(address),
            abi=abi
        )
    
    def get_events(
        self,
        contract_address: str,
        event_name: str,
        abi: List[Dict],
        from_block: int = 0,
        to_block: int = 'latest'
    ) -> List[Dict]:
        """Get contract events"""
        contract = self.get_contract(contract_address, abi)
        event = getattr(contract.events, event_name)
        
        filter_params = {
            'fromBlock': from_block,
            'toBlock': to_block
        }
        
        logs = event.get_logs(filter_params)
        return [dict(log) for log in logs]
    
    def get_storage_at(self, address: str, slot: int) -> bytes:
        """Get storage at a specific slot"""
        return self.w3.eth.get_storage_at(address, slot)
    
    def get_code(self, address: str) -> bytes:
        """Get contract code at address"""
        return self.w3.eth.get_code(address)
    
    def is_contract(self, address: str) -> bool:
        """Check if address is a contract"""
        code = self.get_code(address)
        return len(code) > 0
    
    def subscribe_new_blocks(self, callback) -> Any:
        """Subscribe to new blocks (WebSocket required)"""
        # This requires a WebSocket connection
        pass
    
    def get_network_info(self) -> Dict[str, Any]:
        """Get network information"""
        return {
            "name": self.config.name,
            "chain_id": self.config.chain_id,
            "rpc_url": self.config.rpc_url,
            "explorer_url": self.config.explorer_url,
            "currency": self.config.currency,
            "is_testnet": self.config.is_testnet,
            "connected": self._connected,
            "current_block": self.get_block_number() if self._connected else 0
        }
    
    def format_eth(self, value: int) -> str:
        """Format wei to ETH string"""
        return f"{self.w3.from_wei(value, 'ether')} {self.config.currency}"
    
    def format_gwei(self, value: int) -> str:
        """Format wei to Gwei string"""
        return f"{self.w3.from_wei(value, 'gwei')} Gwei"
    
    def switch_network(self, config: NetworkConfig) -> bool:
        """Switch to a different network"""
        self.config = config
        self._w3 = None
        self._async_w3 = None
        return self.connect()
    
    def verify_signature(
        self,
        message: str,
        signature: str,
        address: str
    ) -> bool:
        """Verify a message signature"""
        try:
            message_hash = self.w3.keccak(text=message)
            recovered = Account.recover_hash(message_hash, signature=signature)
            return recovered.lower() == address.lower()
        except Exception as e:
            logger.error(f"Signature verification failed: {e}")
            return False
    
    def sign_message(self, message: str, private_key: str) -> str:
        """Sign a message with private key"""
        message_hash = self.w3.keccak(text=message)
        account = Account.from_key(private_key)
        signature = account.sign_hash(message_hash)
        return signature.signature.hex()
    
    def get_explorer_url(self, tx_hash: str) -> str:
        """Get block explorer URL for transaction"""
        if self.config.explorer_url:
            return f"{self.config.explorer_url}/tx/{tx_hash}"
        return ""
    
    def get_address_url(self, address: str) -> str:
        """Get block explorer URL for address"""
        if self.config.explorer_url:
            return f"{self.config.explorer_url}/address/{address}"
        return ""