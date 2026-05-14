"""
Helper utilities for Quantum Cryptocurrency Console
"""
import hashlib
import secrets
import time
from typing import Any, Dict, List, Optional, Union
from functools import wraps
from datetime import datetime, timedelta
import asyncio


def timing_decorator(func):
    """Decorator to measure function execution time"""
    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        end = time.perf_counter()
        print(f"{func.__name__} took {end - start:.4f} seconds")
        return result
    
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = await func(*args, **kwargs)
        end = time.perf_counter()
        print(f"{func.__name__} took {end - start:.4f} seconds")
        return result
    
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    return sync_wrapper


def retry_decorator(max_retries: int = 3, delay: float = 1.0, exceptions: tuple = (Exception,)):
    """Decorator to retry failed operations"""
    def decorator(func):
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        time.sleep(delay * (attempt + 1))
            raise last_exception
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        await asyncio.sleep(delay * (attempt + 1))
            raise last_exception
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper
    return decorator


class CryptoHelpers:
    """Cryptographic helper functions"""
    
    @staticmethod
    def hash_sha256(data: Union[str, bytes]) -> str:
        """Compute SHA-256 hash"""
        if isinstance(data, str):
            data = data.encode('utf-8')
        return hashlib.sha256(data).hexdigest()
    
    @staticmethod
    def hash_keccak256(data: Union[str, bytes]) -> str:
        """Compute Keccak-256 hash (Ethereum style)"""
        from hashlib import sha3_256
        if isinstance(data, str):
            data = data.encode('utf-8')
        # Note: This is SHA3-256, not Keccak-256. For actual Keccak-256, use pycryptodome
        return sha3_256(data).hexdigest()
    
    @staticmethod
    def generate_secure_random(length: int = 32) -> bytes:
        """Generate cryptographically secure random bytes"""
        return secrets.token_bytes(length)
    
    @staticmethod
    def bytes_to_hex(data: bytes) -> str:
        """Convert bytes to hex string"""
        return '0x' + data.hex()
    
    @staticmethod
    def hex_to_bytes(hex_string: str) -> bytes:
        """Convert hex string to bytes"""
        if hex_string.startswith('0x'):
            hex_string = hex_string[2:]
        return bytes.fromhex(hex_string)


class FormatHelpers:
    """Formatting helper functions"""
    
    @staticmethod
    def format_address(address: str) -> str:
        """Format Ethereum address with checksum"""
        if not address:
            return ""
        # Remove 0x prefix if present
        address = address.lower().replace('0x', '')
        
        # Compute checksum
        from hashlib import sha3_256
        hash_result = sha3_256(address.encode()).hexdigest()
        
        # Apply checksum formatting
        result = '0x'
        for i, char in enumerate(address):
            if char in '0123456789':
                result += char
            elif int(hash_result[i], 16) >= 8:
                result += char.upper()
            else:
                result += char
        
        return result
    
    @staticmethod
    def format_ether(wei: int) -> str:
        """Format wei to ether string"""
        ether = wei / 1e18
        if ether < 0.0001:
            return f"{ether:.10f} ETH"
        elif ether < 1:
            return f"{ether:.6f} ETH"
        else:
            return f"{ether:.4f} ETH"
    
    @staticmethod
    def format_gwei(wei: int) -> str:
        """Format wei to gwei string"""
        gwei = wei / 1e9
        return f"{gwei:.2f} Gwei"
    
    @staticmethod
    def format_timestamp(timestamp: int) -> str:
        """Format Unix timestamp to readable string"""
        dt = datetime.fromtimestamp(timestamp)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    
    @staticmethod
    def truncate_hash(hash_string: str, start: int = 6, end: int = 4) -> str:
        """Truncate a hash for display"""
        if not hash_string:
            return ""
        if len(hash_string) <= start + end:
            return hash_string
        return f"{hash_string[:start]}...{hash_string[-end:]}"


class ValidationHelpers:
    """Validation helper functions"""
    
    @staticmethod
    def is_valid_address(address: str) -> bool:
        """Check if string is valid Ethereum address"""
        if not address:
            return False
        if not address.startswith('0x'):
            return False
        if len(address) != 42:
            return False
        try:
            int(address, 16)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def is_valid_private_key(key: str) -> bool:
        """Check if string is valid private key"""
        if not key:
            return False
        if key.startswith('0x'):
            key = key[2:]
        if len(key) != 64:
            return False
        try:
            int(key, 16)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def is_valid_tx_hash(hash_string: str) -> bool:
        """Check if string is valid transaction hash"""
        if not hash_string:
            return False
        if not hash_string.startswith('0x'):
            return False
        if len(hash_string) != 66:
            return False
        try:
            int(hash_string, 16)
            return True
        except ValueError:
            return False


class DataHelpers:
    """Data manipulation helpers"""
    
    @staticmethod
    def merge_dicts(*dicts: Dict) -> Dict:
        """Deep merge multiple dictionaries"""
        result = {}
        for d in dicts:
            for key, value in d.items():
                if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                    result[key] = DataHelpers.merge_dicts(result[key], value)
                else:
                    result[key] = value
        return result
    
    @staticmethod
    def chunk_list(lst: List, chunk_size: int) -> List[List]:
        """Split list into chunks"""
        return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]
    
    @staticmethod
    def flatten_list(lst: List) -> List:
        """Flatten nested list"""
        result = []
        for item in lst:
            if isinstance(item, list):
                result.extend(DataHelpers.flatten_list(item))
            else:
                result.append(item)
        return result


class RateLimiter:
    """Simple rate limiter for API calls"""
    
    def __init__(self, calls_per_second: int = 10):
        self.calls_per_second = calls_per_second
        self.min_interval = 1.0 / calls_per_second
        self.last_call = 0.0
    
    def wait(self):
        """Wait if necessary to respect rate limit"""
        now = time.time()
        elapsed = now - self.last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_call = time.time()
    
    async def async_wait(self):
        """Async wait if necessary"""
        now = time.time()
        elapsed = now - self.last_call
        if elapsed < self.min_interval:
            await asyncio.sleep(self.min_interval - elapsed)
        self.last_call = time.time()


class Cache:
    """Simple in-memory cache with TTL"""
    
    def __init__(self, default_ttl: int = 300):
        self.default_ttl = default_ttl
        self._cache: Dict[str, tuple] = {}
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if key in self._cache:
            value, expires_at = self._cache[key]
            if time.time() < expires_at:
                return value
            del self._cache[key]
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        """Set value in cache"""
        expires_at = time.time() + (ttl or self.default_ttl)
        self._cache[key] = (value, expires_at)
    
    def delete(self, key: str):
        """Delete value from cache"""
        if key in self._cache:
            del self._cache[key]
    
    def clear(self):
        """Clear all cached values"""
        self._cache.clear()
    
    def cleanup(self):
        """Remove expired entries"""
        now = time.time()
        expired = [k for k, (v, exp) in self._cache.items() if exp <= now]
        for key in expired:
            del self._cache[key]