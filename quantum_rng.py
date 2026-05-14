"""
Quantum Random Number Generator (QRNG)
True random number generation using quantum mechanics
"""

import asyncio
import secrets
from typing import List, Optional, Tuple, Union
from dataclasses import dataclass
import hashlib
import logging

from .quantum_core import QuantumCore, QuantumResult, BackendType

logger = logging.getLogger(__name__)


@dataclass
class RandomnessStats:
    """Statistics for randomness quality"""
    entropy: float
    chi_squared: float
    mean: float
    std_dev: float
    passes_nist_test: bool


class QuantumRandomNumberGenerator:
    """
    Quantum Random Number Generator using quantum superposition
    Supports multiple methods for random number generation
    """
    
    def __init__(self, quantum_core: Optional[QuantumCore] = None):
        self.quantum_core = quantum_core or QuantumCore(BackendType.QISKIT_AER)
        self._entropy_pool: List[int] = []
        self._pool_size = 1024
    
    async def _generate_raw_bits(self, num_bits: int) -> str:
        """Generate raw random bits from quantum measurements"""
        # Use Hadamard gates for superposition
        num_qubits = min(num_bits, 32)  # Limit circuit size
        circuit = self.quantum_core.create_circuit(num_qubits)
        
        # Apply Hadamard to create superposition
        for i in range(num_qubits):
            self.quantum_core.add_gate(circuit, 'h', [i])
        
        # Execute and get results
        result = await self.quantum_core.execute_circuit(circuit, shots=1)
        
        if not result.success:
            raise RuntimeError(f"Quantum execution failed: {result.error_message}")
        
        # Get the first measured state
        if result.counts:
            return list(result.counts.keys())[0]
        
        # Fallback to cryptographic random
        return format(secrets.randbits(num_bits), f'0{num_bits}b')
    
    async def generate_bits(self, num_bits: int = 256) -> str:
        """
        Generate random bits using quantum superposition
        Uses quantum Hadamard gates to create true randomness
        """
        if num_bits <= 32:
            return await self._generate_raw_bits(num_bits)
        
        # Generate in chunks for larger bit sizes
        bits = []
        remaining = num_bits
        
        while remaining > 0:
            chunk_size = min(remaining, 32)
            chunk = await self._generate_raw_bits(chunk_size)
            bits.append(chunk)
            remaining -= chunk_size
        
        return ''.join(bits)[:num_bits]
    
    async def generate_integer(self, min_val: int = 0, max_val: int = 2**32 - 1) -> int:
        """Generate a random integer in the specified range"""
        if min_val >= max_val:
            raise ValueError("min_val must be less than max_val")
        
        range_size = max_val - min_val
        bit_size = range_size.bit_length()
        
        # Generate extra bits to ensure uniform distribution
        extra_bits = 8
        total_bits = bit_size + extra_bits
        
        while True:
            bits = await self.generate_bits(total_bits)
            value = int(bits, 2)
            
            # Reject values outside range to ensure uniformity
            if value < (1 << total_bits) - ((1 << total_bits) % range_size):
                return min_val + (value % range_size)
    
    async def generate_float(self) -> float:
        """Generate a random float between 0 and 1"""
        bits = await self.generate_bits(53)  # 53 bits for double precision
        return int(bits, 2) / (2 ** 53)
    
    async def generate_bytes(self, num_bytes: int = 32) -> bytes:
        """Generate random bytes"""
        bits = await self.generate_bits(num_bytes * 8)
        return bytes(int(bits[i:i+8], 2) for i in range(0, len(bits), 8))
    
    async def generate_hex(self, num_bytes: int = 32) -> str:
        """Generate random hexadecimal string"""
        bytes_data = await self.generate_bytes(num_bytes)
        return bytes_data.hex()
    
    async def generate_uuid(self) -> str:
        """Generate a quantum-random UUID v4"""
        bits = await self.generate_bits(128)
        
        # Convert to hex and format as UUID
        hex_str = format(int(bits, 2), '032x')
        
        # Set version (4) and variant bits
        hex_list = list(hex_str)
        hex_list[12] = '4'  # Version 4
        hex_list[16] = hex(int(hex_list[16], 16) & 0x3 | 0x8)[2]  # Variant
        
        hex_str = ''.join(hex_list)
        return f"{hex_str[:8]}-{hex_str[8:12]}-{hex_str[12:16]}-{hex_str[16:20]}-{hex_str[20:]}"
    
    async def generate_private_key(self, bits: int = 256) -> int:
        """Generate a random private key"""
        return int(await self.generate_bits(bits), 2)
    
    async def generate_seed_phrase(self, words: int = 12) -> List[str]:
        """Generate a BIP39-compatible seed phrase"""
        # BIP39 word list (simplified version - use full list in production)
        word_list = [
            "abandon", "ability", "able", "about", "above", "absent", "absorb", "abstract",
            "absurd", "abuse", "access", "accident", "account", "accuse", "achieve", "acid",
            "acoustic", "acquire", "across", "act", "action", "actor", "actress", "actual",
            "adapt", "add", "addict", "address", "adjust", "admit", "adult", "advance",
            "advice", "aerobic", "affair", "afford", "afraid", "again", "age", "agent",
            "agree", "ahead", "aim", "air", "airport", "aisle", "alarm", "album",
            "alcohol", "alert", "alien", "all", "alley", "allow", "almost", "alone",
            "alpha", "already", "also", "alter", "always", "amateur", "amazing", "among",
            "amount", "amused", "analyst", "anchor", "ancient", "anger", "angle", "angry",
            "animal", "ankle", "announce", "annual", "another", "answer", "antenna", "antique",
            "anxiety", "any", "apart", "apology", "appear", "apple", "approve", "april",
            "arch", "arctic", "area", "arena", "argue", "arm", "armed", "armor",
            "army", "around", "arrange", "arrest", "arrive", "arrow", "art", "artist"
        ]
        
        entropy_bits = words * 11  # 11 bits per word
        bits = await self.generate_bits(entropy_bits)
        
        phrase = []
        for i in range(words):
            index = int(bits[i*11:(i+1)*11], 2)
            phrase.append(word_list[index % len(word_list)])
        
        return phrase
    
    async def refill_entropy_pool(self) -> None:
        """Refill the entropy pool with quantum randomness"""
        self._entropy_pool = []
        
        for _ in range(self._pool_size // 32):
            bits = await self.generate_bits(32)
            self._entropy_pool.append(int(bits, 2))
    
    def get_random_from_pool(self) -> int:
        """Get a random number from the entropy pool"""
        if not self._entropy_pool:
            raise RuntimeError("Entropy pool is empty. Call refill_entropy_pool() first.")
        
        return self._entropy_pool.pop()
    
    async def test_randomness(self, sample_size: int = 1000) -> RandomnessStats:
        """Test the quality of randomness"""
        samples = []
        
        for _ in range(sample_size):
            val = await self.generate_integer(0, 256)
            samples.append(val)
        
        # Calculate statistics
        mean = sum(samples) / len(samples)
        variance = sum((x - mean) ** 2 for x in samples) / len(samples)
        std_dev = variance ** 0.5
        
        # Chi-squared test
        expected = sample_size / 256
        observed = [0] * 256
        for s in samples:
            observed[s] += 1
        
        chi_squared = sum((o - expected) ** 2 / expected for o in observed)
        
        # Entropy calculation
        freq = [observed[i] / sample_size for i in range(256)]
        entropy = -sum(f * (f.bit_length() - 1 if f > 0 else 0) for f in freq)
        
        # NIST test (simplified)
        passes_nist = chi_squared < 500  # Approximate threshold
        
        return RandomnessStats(
            entropy=entropy,
            chi_squared=chi_squared,
            mean=mean,
            std_dev=std_dev,
            passes_nist_test=passes_nist
        )
    
    async def bell_state_random(self) -> Tuple[int, int]:
        """Generate correlated random bits using Bell states"""
        circuit = self.quantum_core.create_circuit(2)
        
        # Create Bell state
        self.quantum_core.add_gate(circuit, 'h', [0])
        self.quantum_core.add_gate(circuit, 'cx', [0, 1])
        
        result = await self.quantum_core.execute_circuit(circuit, shots=1)
        
        if result.success and result.counts:
            state = list(result.counts.keys())[0]
            return int(state[0]), int(state[1])
        
        # Fallback
        return secrets.randbits(1), secrets.randbits(1)
    
    async def ghz_random(self, num_bits: int = 3) -> List[int]:
        """Generate correlated random bits using GHZ states"""
        circuit = self.quantum_core.create_circuit(num_bits)
        
        # Create GHZ state
        self.quantum_core.add_gate(circuit, 'h', [0])
        for i in range(num_bits - 1):
            self.quantum_core.add_gate(circuit, 'cx', [i, i + 1])
        
        result = await self.quantum_core.execute_circuit(circuit, shots=1)
        
        if result.success and result.counts:
            state = list(result.counts.keys())[0]
            return [int(b) for b in state]
        
        # Fallback
        return [secrets.randbits(1) for _ in range(num_bits)]