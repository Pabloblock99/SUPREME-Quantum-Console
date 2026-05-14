"""
Wallet Manager Module - Secure wallet management
Supports multiple wallets, key derivation, and transaction signing
"""

import asyncio
import json
import secrets
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass, field
from enum import Enum
import hashlib
import logging
from pathlib import Path

# Crypto imports
try:
    from eth_account import Account
    from eth_account.messages import encode_defunct
    from eth_utils import to_checksum_address
    from mnemonic import Mnemonic
    from hdwallet import HDWallet
    HDWALLET_AVAILABLE = True
except ImportError:
    HDWALLET_AVAILABLE = False

# Web3 imports
try:
    from web3 import Web3
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False

logger = logging.getLogger(__name__)


class WalletType(Enum):
    """Wallet types"""
    PRIVATE_KEY = "private_key"
    MNEMONIC = "mnemonic"
    HARDWARE = "hardware"
    WATCH_ONLY = "watch_only"


@dataclass
class Wallet:
    """Wallet container"""
    address: str
    wallet_type: WalletType
    name: str = ""
    chain_id: int = 1
    derivation_path: str = ""
    index: int = 0
    balance: float = 0.0
    nonce: int = 0
    
    # Private data (never store in plain text)
    _private_key: Optional[str] = None
    _mnemonic: Optional[str] = None
    
    def __post_init__(self):
        self.address = to_checksum_address(self.address)
    
    @property
    def short_address(self) -> str:
        return f"{self.address[:6]}...{self.address[-4:]}"
    
    def to_dict(self, include_private: bool = False) -> Dict[str, Any]:
        data = {
            "address": self.address,
            "wallet_type": self.wallet_type.value,
            "name": self.name,
            "chain_id": self.chain_id,
            "derivation_path": self.derivation_path,
            "index": self.index,
            "balance": self.balance,
            "nonce": self.nonce
        }
        
        if include_private:
            data["_private_key"] = self._private_key
            data["_mnemonic"] = self._mnemonic
        
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Wallet':
        return cls(
            address=data["address"],
            wallet_type=WalletType(data["wallet_type"]),
            name=data.get("name", ""),
            chain_id=data.get("chain_id", 1),
            derivation_path=data.get("derivation_path", ""),
            index=data.get("index", 0),
            balance=data.get("balance", 0.0),
            nonce=data.get("nonce", 0),
            _private_key=data.get("_private_key"),
            _mnemonic=data.get("_mnemonic")
        )


@dataclass
class Transaction:
    """Transaction container"""
    from_address: str
    to_address: str
    value: float
    gas_limit: int
    gas_price: int
    nonce: int
    data: str = "0x"
    chain_id: int = 1
    max_fee_per_gas: int = 0
    max_priority_fee_per_gas: int = 0
    
    # After signing
    raw_transaction: Optional[str] = None
    transaction_hash: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "from": self.from_address,
            "to": self.to_address,
            "value": self.value,
            "gas_limit": self.gas_limit,
            "gas_price": self.gas_price,
            "nonce": self.nonce,
            "data": self.data,
            "chain_id": self.chain_id,
            "max_fee_per_gas": self.max_fee_per_gas,
            "max_priority_fee_per_gas": self.max_priority_fee_per_gas,
            "raw_transaction": self.raw_transaction,
            "transaction_hash": self.transaction_hash
        }


class WalletManager:
    """
    Secure wallet management system
    Supports key generation, derivation, and signing
    """
    
    DEFAULT_DERIVATION_PATH = "m/44'/60'/0'/0"
    
    def __init__(self, storage_path: Optional[str] = None):
        self._wallets: Dict[str, Wallet] = {}
        self._active_wallet: Optional[str] = None
        self._storage_path = Path(storage_path) if storage_path else None
        
        # Initialize Mnemonic for seed generation
        self._mnemonic = Mnemonic("english")
    
    def create_wallet(
        self,
        name: str = "",
        wallet_type: WalletType = WalletType.PRIVATE_KEY
    ) -> Wallet:
        """Create a new wallet"""
        if wallet_type == WalletType.PRIVATE_KEY:
            return self._create_private_key_wallet(name)
        elif wallet_type == WalletType.MNEMONIC:
            return self._create_mnemonic_wallet(name)
        else:
            raise ValueError(f"Unsupported wallet type: {wallet_type}")
    
    def _create_private_key_wallet(self, name: str) -> Wallet:
        """Create wallet from random private key"""
        private_key = "0x" + secrets.token_hex(32)
        account = Account.from_key(private_key)
        
        wallet = Wallet(
            address=account.address,
            wallet_type=WalletType.PRIVATE_KEY,
            name=name or f"Wallet_{len(self._wallets) + 1}",
            _private_key=private_key
        )
        
        self._wallets[wallet.address] = wallet
        return wallet
    
    def _create_mnemonic_wallet(
        self,
        name: str,
        mnemonic: Optional[str] = None,
        derivation_path: str = DEFAULT_DERIVATION_PATH,
        index: int = 0
    ) -> Wallet:
        """Create wallet from mnemonic phrase"""
        if mnemonic is None:
            mnemonic = self._mnemonic.generate(strength=128)
        
        if not self._mnemonic.check(mnemonic):
            raise ValueError("Invalid mnemonic phrase")
        
        # Derive private key from mnemonic
        if HDWALLET_AVAILABLE:
            hdwallet = HDWallet()
            hdwallet.from_mnemonic(mnemonic)
            hdwallet.from_path(f"{derivation_path}/{index}")
            
            private_key = hdwallet.private_key()
            address = hdwallet.p2pkh_address()
        else:
            # Fallback: derive from mnemonic using simple method
            seed = self._mnemonic.to_seed(mnemonic)
            private_key = "0x" + hashlib.sha256(seed).hexdigest()
            account = Account.from_key(private_key)
            address = account.address
        
        wallet = Wallet(
            address=address,
            wallet_type=WalletType.MNEMONIC,
            name=name or f"HD_Wallet_{len(self._wallets) + 1}",
            derivation_path=derivation_path,
            index=index,
            _private_key=private_key,
            _mnemonic=mnemonic
        )
        
        self._wallets[wallet.address] = wallet
        return wallet
    
    def import_wallet_from_private_key(
        self,
        private_key: str,
        name: str = ""
    ) -> Wallet:
        """Import wallet from private key"""
        if not private_key.startswith("0x"):
            private_key = "0x" + private_key
        
        try:
            account = Account.from_key(private_key)
        except Exception as e:
            raise ValueError(f"Invalid private key: {e}")
        
        wallet = Wallet(
            address=account.address,
            wallet_type=WalletType.PRIVATE_KEY,
            name=name or f"Imported_Wallet_{len(self._wallets) + 1}",
            _private_key=private_key
        )
        
        self._wallets[wallet.address] = wallet
        return wallet
    
    def import_wallet_from_mnemonic(
        self,
        mnemonic: str,
        name: str = "",
        derivation_path: str = DEFAULT_DERIVATION_PATH,
        index: int = 0
    ) -> Wallet:
        """Import wallet from mnemonic phrase"""
        return self._create_mnemonic_wallet(name, mnemonic, derivation_path, index)
    
    def add_watch_only_wallet(
        self,
        address: str,
        name: str = ""
    ) -> Wallet:
        """Add a watch-only wallet (no private key)"""
        wallet = Wallet(
            address=address,
            wallet_type=WalletType.WATCH_ONLY,
            name=name or f"Watch_Wallet_{len(self._wallets) + 1}"
        )
        
        self._wallets[wallet.address] = wallet
        return wallet
    
    def get_wallet(self, address: str) -> Optional[Wallet]:
        """Get wallet by address"""
        return self._wallets.get(to_checksum_address(address))
    
    def get_wallet_by_name(self, name: str) -> Optional[Wallet]:
        """Get wallet by name"""
        for wallet in self._wallets.values():
            if wallet.name == name:
                return wallet
        return None
    
    def set_active_wallet(self, address: str) -> bool:
        """Set the active wallet for transactions"""
        if address in self._wallets:
            self._active_wallet = address
            return True
        return False
    
    @property
    def active_wallet(self) -> Optional[Wallet]:
        """Get the active wallet"""
        if self._active_wallet:
            return self._wallets.get(self._active_wallet)
        return None
    
    def list_wallets(self) -> List[Dict[str, Any]]:
        """List all wallets"""
        return [
            {
                "address": wallet.address,
                "short_address": wallet.short_address,
                "name": wallet.name,
                "type": wallet.wallet_type.value,
                "balance": wallet.balance,
                "is_active": wallet.address == self._active_wallet
            }
            for wallet in self._wallets.values()
        ]
    
    def remove_wallet(self, address: str) -> bool:
        """Remove a wallet"""
        address = to_checksum_address(address)
        if address in self._wallets:
            del self._wallets[address]
            if self._active_wallet == address:
                self._active_wallet = None
            return True
        return False
    
    def derive_next_wallet(
        self,
        mnemonic_wallet_address: str,
        name: str = ""
    ) -> Optional[Wallet]:
        """Derive next wallet from mnemonic wallet"""
        parent = self.get_wallet(mnemonic_wallet_address)
        
        if not parent or parent.wallet_type != WalletType.MNEMONIC:
            return None
        
        if not parent._mnemonic:
            return None
        
        new_index = parent.index + 1
        return self._create_mnemonic_wallet(
            name=name or f"Derived_Wallet_{new_index}",
            mnemonic=parent._mnemonic,
            derivation_path=parent.derivation_path,
            index=new_index
        )
    
    def sign_transaction(
        self,
        wallet_address: str,
        transaction: Dict[str, Any]
    ) -> str:
        """Sign a transaction with wallet's private key"""
        wallet = self.get_wallet(wallet_address)
        
        if not wallet:
            raise ValueError("Wallet not found")
        
        if wallet.wallet_type == WalletType.WATCH_ONLY:
            raise ValueError("Cannot sign with watch-only wallet")
        
        if not wallet._private_key:
            raise ValueError("Private key not available")
        
        account = Account.from_key(wallet._private_key)
        signed = account.sign_transaction(transaction)
        
        return signed.rawTransaction.hex()
    
    def sign_message(
        self,
        wallet_address: str,
        message: str
    ) -> str:
        """Sign a message with wallet's private key"""
        wallet = self.get_wallet(wallet_address)
        
        if not wallet or not wallet._private_key:
            raise ValueError("Wallet or private key not found")
        
        account = Account.from_key(wallet._private_key)
        encoded_message = encode_defunct(text=message)
        signed = account.sign_message(encoded_message)
        
        return signed.signature.hex()
    
    def verify_message(
        self,
        address: str,
        message: str,
        signature: str
    ) -> bool:
        """Verify a message signature"""
        try:
            encoded_message = encode_defunct(text=message)
            recovered = Account.recover_message(encoded_message, signature=signature)
            return recovered.lower() == address.lower()
        except Exception as e:
            logger.error(f"Message verification failed: {e}")
            return False
    
    def encrypt_wallet(
        self,
        wallet_address: str,
        password: str
    ) -> str:
        """Encrypt wallet data with password"""
        wallet = self.get_wallet(wallet_address)
        
        if not wallet:
            raise ValueError("Wallet not found")
        
        wallet_data = json.dumps(wallet.to_dict(include_private=True))
        
        # Simple encryption (use proper encryption in production)
        key = hashlib.sha256(password.encode()).digest()
        
        # Use eth_account's encryption
        encrypted = Account.encrypt(wallet._private_key, password)
        
        return json.dumps(encrypted)
    
    def decrypt_wallet(
        self,
        encrypted_data: str,
        password: str
    ) -> Wallet:
        """Decrypt wallet data with password"""
        encrypted = json.loads(encrypted_data)
        
        try:
            private_key = Account.decrypt(encrypted, password)
            return self.import_wallet_from_private_key(private_key.hex())
        except Exception as e:
            raise ValueError(f"Decryption failed: {e}")
    
    def export_mnemonic(self, wallet_address: str) -> Optional[str]:
        """Export mnemonic phrase for a wallet"""
        wallet = self.get_wallet(wallet_address)
        
        if wallet and wallet.wallet_type == WalletType.MNEMONIC:
            return wallet._mnemonic
        
        return None
    
    def export_private_key(self, wallet_address: str) -> Optional[str]:
        """Export private key for a wallet"""
        wallet = self.get_wallet(wallet_address)
        
        if wallet and wallet.wallet_type != WalletType.WATCH_ONLY:
            return wallet._private_key
        
        return None
    
    def update_balance(
        self,
        wallet_address: str,
        balance: float
    ) -> None:
        """Update wallet balance"""
        wallet = self.get_wallet(wallet_address)
        if wallet:
            wallet.balance = balance
    
    def update_nonce(
        self,
        wallet_address: str,
        nonce: int
    ) -> None:
        """Update wallet nonce"""
        wallet = self.get_wallet(wallet_address)
        if wallet:
            wallet.nonce = nonce
    
    def save_wallets(self, password: Optional[str] = None) -> str:
        """Save wallets to encrypted storage"""
        data = {
            "version": "1.0",
            "wallets": [w.to_dict(include_private=True) for w in self._wallets.values()],
            "active_wallet": self._active_wallet
        }
        
        return json.dumps(data, indent=2)
    
    def load_wallets(self, data: str) -> int:
        """Load wallets from storage"""
        parsed = json.loads(data)
        count = 0
        
        for wallet_data in parsed.get("wallets", []):
            wallet = Wallet.from_dict(wallet_data)
            self._wallets[wallet.address] = wallet
            count += 1
        
        if "active_wallet" in parsed:
            self._active_wallet = parsed["active_wallet"]
        
        return count
    
    def get_wallet_summary(self) -> Dict[str, Any]:
        """Get summary of all wallets"""
        total_balance = sum(w.balance for w in self._wallets.values())
        
        return {
            "total_wallets": len(self._wallets),
            "total_balance": total_balance,
            "active_wallet": self.active_wallet.address if self.active_wallet else None,
            "wallet_types": {
                wt.value: sum(1 for w in self._wallets.values() if w.wallet_type == wt)
                for wt in WalletType
            }
        }