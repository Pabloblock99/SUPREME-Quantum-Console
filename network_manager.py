"""
Network Manager Module - Manage blockchain network connections
Supports multiple networks, switching, and network-specific configurations
"""

import asyncio
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum
import logging

try:
    from web3 import Web3, AsyncWeb3
    from web3.providers import HTTPProvider, WebSocketProvider
    from web3.providers.async_rpc import AsyncHTTPProvider
    from web3.middleware import geth_poa_middleware
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False

logger = logging.getLogger(__name__)


class NetworkType(Enum):
    """Network types"""
    MAINNET = "mainnet"
    TESTNET = "testnet"
    LOCAL = "local"


@dataclass
class NetworkProfile:
    """Network configuration profile"""
    name: str
    chain_id: int
    rpc_url: str
    network_type: NetworkType
    currency: str = "ETH"
    decimals: int = 18
    explorer_url: Optional[str] = None
    explorer_api_url: Optional[str] = None
    
    # Gas settings
    default_gas_multiplier: float = 1.0
    supports_eip1559: bool = True
    
    # Feature flags
    supports_trace: bool = False
    supports_mempool: bool = True
    
    @classmethod
    def ethereum_mainnet(cls, rpc_url: str) -> 'NetworkProfile':
        return cls(
            name="Ethereum",
            chain_id=1,
            rpc_url=rpc_url,
            network_type=NetworkType.MAINNET,
            explorer_url="https://etherscan.io",
            explorer_api_url="https://api.etherscan.io/api"
        )
    
    @classmethod
    def sepolia(cls, rpc_url: str) -> 'NetworkProfile':
        return cls(
            name="Sepolia",
            chain_id=11155111,
            rpc_url=rpc_url,
            network_type=NetworkType.TESTNET,
            explorer_url="https://sepolia.etherscan.io",
            explorer_api_url="https://api-sepolia.etherscan.io/api"
        )
    
    @classmethod
    def polygon_mainnet(cls, rpc_url: str) -> 'NetworkProfile':
        return cls(
            name="Polygon",
            chain_id=137,
            rpc_url=rpc_url,
            network_type=NetworkType.MAINNET,
            currency="MATIC",
            explorer_url="https://polygonscan.com",
            explorer_api_url="https://api.polygonscan.com/api",
            supports_eip1559=True
        )
    
    @classmethod
    def arbitrum_one(cls, rpc_url: str) -> 'NetworkProfile':
        return cls(
            name="Arbitrum",
            chain_id=42161,
            rpc_url=rpc_url,
            network_type=NetworkType.MAINNET,
            explorer_url="https://arbiscan.io",
            explorer_api_url="https://api.arbiscan.io/api",
            supports_eip1559=True
        )
    
    @classmethod
    def optimism(cls, rpc_url: str) -> 'NetworkProfile':
        return cls(
            name="Optimism",
            chain_id=10,
            rpc_url=rpc_url,
            network_type=NetworkType.MAINNET,
            explorer_url="https://optimistic.etherscan.io",
            explorer_api_url="https://api-optimistic.etherscan.io/api",
            supports_eip1559=True
        )
    
    @classmethod
    def base(cls, rpc_url: str) -> 'NetworkProfile':
        return cls(
            name="Base",
            chain_id=8453,
            rpc_url=rpc_url,
            network_type=NetworkType.MAINNET,
            explorer_url="https://basescan.org",
            explorer_api_url="https://api.basescan.org/api",
            supports_eip1559=True
        )
    
    @classmethod
    def local(cls, port: int = 8545) -> 'NetworkProfile':
        return cls(
            name="Local",
            chain_id=31337,
            rpc_url=f"http://127.0.0.1:{port}",
            network_type=NetworkType.LOCAL,
            supports_eip1559=False
        )


class NetworkManager:
    """
    Manage blockchain network connections
    """
    
    # Default network configurations
    DEFAULT_NETWORKS = {
        "ethereum": NetworkProfile.ethereum_mainnet,
        "sepolia": NetworkProfile.sepolia,
        "polygon": NetworkProfile.polygon_mainnet,
        "arbitrum": NetworkProfile.arbitrum_one,
        "optimism": NetworkProfile.optimism,
        "base": NetworkProfile.base,
        "local": NetworkProfile.local
    }
    
    def __init__(self):
        if not WEB3_AVAILABLE:
            raise ImportError("Web3 is not installed")
        
        self._networks: Dict[str, NetworkProfile] = {}
        self._connections: Dict[str, Web3] = {}
        self._active_network: Optional[str] = None
        
        # Register default networks
        for name, profile_factory in self.DEFAULT_NETWORKS.items():
            # Store factory for lazy initialization
            pass
    
    def register_network(self, profile: NetworkProfile) -> None:
        """Register a network profile"""
        self._networks[profile.name.lower()] = profile
    
    def connect(self, network_name: str, rpc_url: Optional[str] = None) -> Web3:
        """Connect to a network"""
        network_key = network_name.lower()
        
        # Check if already connected
        if network_key in self._connections:
            return self._connections[network_key]
        
        # Get or create profile
        if network_key in self._networks:
            profile = self._networks[network_key]
            if rpc_url:
                profile.rpc_url = rpc_url
        elif network_name in self.DEFAULT_NETWORKS:
            profile = self.DEFAULT_NETWORKS[network_name](rpc_url or "")
            self._networks[network_key] = profile
        else:
            raise ValueError(f"Unknown network: {network_name}")
        
        # Create connection
        provider = HTTPProvider(profile.rpc_url)
        w3 = Web3(provider)
        
        # Add POA middleware for certain networks
        if profile.chain_id in [137, 42161, 10, 8453, 80001, 421614]:
            w3.middleware_onion.inject(geth_poa_middleware, layer=0)
        
        # Verify connection
        if not w3.is_connected():
            raise ConnectionError(f"Failed to connect to {network_name}")
        
        # Verify chain ID
        actual_chain_id = w3.eth.chain_id
        if actual_chain_id != profile.chain_id:
            raise ValueError(
                f"Chain ID mismatch: expected {profile.chain_id}, got {actual_chain_id}"
            )
        
        self._connections[network_key] = w3
        self._active_network = network_key
        
        logger.info(f"Connected to {profile.name} (Chain ID: {profile.chain_id})")
        return w3
    
    async def async_connect(self, network_name: str, rpc_url: Optional[str] = None) -> AsyncWeb3:
        """Asynchronously connect to a network"""
        network_key = network_name.lower()
        
        if network_key in self._networks:
            profile = self._networks[network_key]
            if rpc_url:
                profile.rpc_url = rpc_url
        elif network_name in self.DEFAULT_NETWORKS:
            profile = self.DEFAULT_NETWORKS[network_name](rpc_url or "")
            self._networks[network_key] = profile
        else:
            raise ValueError(f"Unknown network: {network_name}")
        
        async_w3 = AsyncWeb3(AsyncHTTPProvider(profile.rpc_url))
        
        if not await async_w3.is_connected():
            raise ConnectionError(f"Failed to connect to {network_name}")
        
        return async_w3
    
    def get_connection(self, network_name: str = None) -> Web3:
        """Get Web3 connection for a network"""
        network_key = (network_name or self._active_network or "").lower()
        
        if network_key in self._connections:
            return self._connections[network_key]
        
        raise ValueError(f"Not connected to {network_name}")
    
    @property
    def active_network(self) -> Optional[NetworkProfile]:
        """Get the active network profile"""
        if self._active_network:
            return self._networks.get(self._active_network)
        return None
    
    @property
    def active_w3(self) -> Optional[Web3]:
        """Get the active Web3 connection"""
        if self._active_network:
            return self._connections.get(self._active_network)
        return None
    
    def switch_network(self, network_name: str) -> Web3:
        """Switch to a different network"""
        network_key = network_name.lower()
        
        if network_key in self._connections:
            self._active_network = network_key
            return self._connections[network_key]
        
        return self.connect(network_name)
    
    def disconnect(self, network_name: str = None) -> None:
        """Disconnect from a network"""
        network_key = (network_name or self._active_network or "").lower()
        
        if network_key in self._connections:
            del self._connections[network_key]
        
        if self._active_network == network_key:
            self._active_network = None
    
    def disconnect_all(self) -> None:
        """Disconnect from all networks"""
        self._connections.clear()
        self._active_network = None
    
    def list_networks(self) -> List[Dict[str, Any]]:
        """List all registered networks"""
        networks = []
        
        for name, profile in self._networks.items():
            networks.append({
                "name": profile.name,
                "chain_id": profile.chain_id,
                "type": profile.network_type.value,
                "connected": name in self._connections,
                "active": name == self._active_network,
                "currency": profile.currency,
                "explorer": profile.explorer_url
            })
        
        return networks
    
    def get_network_info(self, network_name: str = None) -> Dict[str, Any]:
        """Get detailed network information"""
        network_key = (network_name or self._active_network or "").lower()
        profile = self._networks.get(network_key)
        
        if not profile:
            return {}
        
        w3 = self._connections.get(network_key)
        
        info = {
            "name": profile.name,
            "chain_id": profile.chain_id,
            "type": profile.network_type.value,
            "currency": profile.currency,
            "decimals": profile.decimals,
            "explorer_url": profile.explorer_url,
            "supports_eip1559": profile.supports_eip1559,
            "connected": w3 is not None and w3.is_connected()
        }
        
        if w3 and w3.is_connected():
            info.update({
                "current_block": w3.eth.block_number,
                "gas_price": str(w3.eth.gas_price),
                "chain_id_verified": w3.eth.chain_id == profile.chain_id
            })
        
        return info
    
    def is_connected(self, network_name: str = None) -> bool:
        """Check if connected to a network"""
        network_key = (network_name or self._active_network or "").lower()
        
        if network_key in self._connections:
            return self._connections[network_key].is_connected()
        
        return False
    
    def get_gas_price(self, network_name: str = None) -> int:
        """Get current gas price for a network"""
        w3 = self.get_connection(network_name)
        return w3.eth.gas_price
    
    def get_block_number(self, network_name: str = None) -> int:
        """Get current block number for a network"""
        w3 = self.get_connection(network_name)
        return w3.eth.block_number
    
    def get_network_for_chain_id(self, chain_id: int) -> Optional[NetworkProfile]:
        """Get network profile by chain ID"""
        for profile in self._networks.values():
            if profile.chain_id == chain_id:
                return profile
        return None
    
    def add_custom_network(
        self,
        name: str,
        chain_id: int,
        rpc_url: str,
        currency: str = "ETH",
        explorer_url: str = None,
        network_type: NetworkType = NetworkType.MAINNET
    ) -> NetworkProfile:
        """Add a custom network"""
        profile = NetworkProfile(
            name=name,
            chain_id=chain_id,
            rpc_url=rpc_url,
            currency=currency,
            explorer_url=explorer_url,
            network_type=network_type
        )
        
        self._networks[name.lower()] = profile
        return profile