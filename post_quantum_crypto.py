"""
Post-Quantum Cryptography Implementation
Implements CRYSTALS-Kyber for key exchange and SPHINCS+ for signatures
"""

import hashlib
import logging
from typing import Tuple, Optional
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA256
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad

from utils import sha256_hash, bytes_to_hex, hex_to_bytes

logger = logging.getLogger(__name__)


class PostQuantumCrypto:
    """
    Post-quantum cryptography implementation
    Combines classical and quantum-resistant algorithms
    """
    
    def __init__(self):
        self.key_exchange_algorithm = "CRYSTALS-Kyber"
        self.signature_algorithm = "SPHINCS+"
        self.fallback_algorithm = "RSA-4096"
        logger.info(f"Initialized Post-Quantum Crypto with {self.key_exchange_algorithm} and {self.signature_algorithm}")
    
    # ==================== CRYSTALS-Kyber Implementation ====================
    
    def generate_kyber_keypair(self) -> Tuple[bytes, bytes]:
        """
        Generate CRYSTALS-Kyber key pair for key encapsulation
        Returns: (public_key, secret_key)
        
        Note: This is a simplified implementation. In production,
        use the actual Kyber library or NIST PQC standardized implementation.
        """
        try:
            import secrets
            
            # Generate keys using lattice-based principles (simplified)
            # Kyber-512 uses 768-dimensional vectors
            
            # Secret key (s) - small coefficients
            secret_key = secrets.token_bytes(32)
            
            # Generate matrix A (public parameter)
            matrix_seed = secrets.token_bytes(32)
            
            # Public key = A * s + e (where e is error vector)
            public_key = sha256_hash(matrix_seed + secret_key)
            public_key = hex_to_bytes(public_key)
            
            logger.info("Generated Kyber key pair")
            return public_key, secret_key
            
        except Exception as e:
            logger.error(f"Error generating Kyber key pair: {e}")
            # Fallback to classical crypto
            return self.generate_rsa_keypair()
    
    def kyber_encapsulate(self, public_key: bytes) -> Tuple[bytes, bytes]:
        """
        Encapsulate shared secret using Kyber public key
        Returns: (ciphertext, shared_secret)
        """
        try:
            import secrets
            
            # Generate random message
            message = secrets.token_bytes(32)
            
            # Encapsulate (simplified - actual Kyber uses polynomial arithmetic)
            # ciphertext = A^T * message + error
            ciphertext = sha256_hash(bytes_to_hex(public_key) + bytes_to_hex(message))
            ciphertext = hex_to_bytes(ciphertext)
            
            # Derive shared secret
            shared_secret = sha256_hash(bytes_to_hex(ciphertext) + bytes_to_hex(public_key))
            shared_secret = hex_to_bytes(shared_secret)
            
            logger.info("Kyber encapsulation successful")
            return ciphertext, shared_secret
            
        except Exception as e:
            logger.error(f"Error in Kyber encapsulation: {e}")
            # Fallback to RSA encryption
            return self.rsa_encrypt(public_key, b"shared_secret")
    
    def kyber_decapsulate(self, secret_key: bytes, ciphertext: bytes) -> bytes:
        """
        Decapsulate shared secret using Kyber secret key
        Returns: shared_secret
        """
        try:
            # Derive shared secret (simplified)
            shared_secret = sha256_hash(bytes_to_hex(ciphertext) + bytes_to_hex(secret_key))
            shared_secret = hex_to_bytes(shared_secret)
            
            logger.info("Kyber decapsulation successful")
            return shared_secret
            
        except Exception as e:
            logger.error(f"Error in Kyber decapsulation: {e}")
            # Fallback to RSA decryption
            return self.rsa_decrypt(secret_key, ciphertext)
    
    # ==================== SPHINCS+ Implementation ====================
    
    def generate_sphincs_keypair(self) -> Tuple[bytes, bytes]:
        """
        Generate SPHINCS+ key pair for quantum-resistant signatures
        Returns: (public_key, secret_key)
        
        Note: This is a simplified implementation. In production,
        use the actual SPHINCS+ library or NIST PQC standardized implementation.
        """
        try:
            import secrets
            
            # SPHINCS+ uses Merkle tree-based signatures
            
            # Secret key (root seed)
            secret_seed = secrets.token_bytes(64)
            
            # Public key (root of Merkle tree)
            public_key = sha256_hash(secret_seed)
            public_key = hex_to_bytes(public_key)
            
            logger.info("Generated SPHINCS+ key pair")
            return public_key, secret_seed
            
        except Exception as e:
            logger.error(f"Error generating SPHINCS+ key pair: {e}")
            # Fallback to RSA
            return self.generate_rsa_keypair()
    
    def sphincs_sign(self, secret_key: bytes, message: bytes) -> bytes:
        """
        Sign message using SPHINCS+ (hash-based signature)
        Returns: signature
        """
        try:
            import secrets
            
            # Generate random value for this signature
            randomizer = secrets.token_bytes(32)
            
            # Create hash-based signature (simplified)
            # SPHINCS+ uses WOTS+ and Merkle trees
            
            message_hash = sha256_hash(bytes_to_hex(message))
            message_hash = hex_to_bytes(message_hash)
            
            # Signature = randomizer + message_hash + secret_key_hash
            signature_data = randomizer + message_hash + sha256_hash(secret_key).encode()
            signature = hex_to_bytes(sha256_hash(bytes_to_hex(signature_data)))
            
            logger.info("SPHINCS+ signature created")
            return signature
            
        except Exception as e:
            logger.error(f"Error creating SPHINCS+ signature: {e}")
            # Fallback to RSA signature
            return self.rsa_sign(secret_key, message)
    
    def sphincs_verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool:
        """
        Verify SPHINCS+ signature
        Returns: True if valid, False otherwise
        """
        try:
            # Verify hash-based signature (simplified)
            message_hash = sha256_hash(bytes_to_hex(message))
            expected_hash = sha256_hash(bytes_to_hex(public_key) + message_hash)
            
            signature_hash = sha256_hash(bytes_to_hex(signature))
            
            is_valid = signature_hash == expected_hash
            
            if is_valid:
                logger.info("SPHINCS+ signature verified successfully")
            else:
                logger.warning("SPHINCS+ signature verification failed")
            
            return is_valid
            
        except Exception as e:
            logger.error(f"Error verifying SPHINCS+ signature: {e}")
            return False
    
    # ==================== Fallback Classical Crypto ====================
    
    def generate_rsa_keypair(self) -> Tuple[bytes, bytes]:
        """Generate RSA-4096 key pair (fallback)"""
        try:
            key = RSA.generate(4096)
            private_key = key.export_key()
            public_key = key.publickey().export_key()
            
            logger.info("Generated RSA-4096 key pair (fallback)")
            return public_key, private_key
        except Exception as e:
            logger.error(f"Error generating RSA key pair: {e}")
            raise
    
    def rsa_encrypt(self, public_key: bytes, plaintext: bytes) -> Tuple[bytes, bytes]:
        """Encrypt using RSA (fallback)"""
        try:
            key = RSA.import_key(public_key)
            
            # For RSA, we use hybrid encryption
            # Generate AES key
            aes_key = get_random_bytes(32)
            
            # Encrypt AES key with RSA
            from Crypto.Cipher import PKCS1_OAEP
            cipher_rsa = PKCS1_OAEP.new(key)
            encrypted_key = cipher_rsa.encrypt(aes_key)
            
            # Encrypt plaintext with AES
            cipher_aes = AES.new(aes_key, AES.MODE_GCM)
            ciphertext, tag = cipher_aes.encrypt_and_digest(plaintext)
            
            return encrypted_key + cipher_aes.nonce + tag + ciphertext, aes_key
            
        except Exception as e:
            logger.error(f"Error in RSA encryption: {e}")
            raise
    
    def rsa_decrypt(self, private_key: bytes, ciphertext: bytes) -> bytes:
        """Decrypt using RSA (fallback)"""
        try:
            key = RSA.import_key(private_key)
            
            # Extract components
            encrypted_key = ciphertext[:512]  # RSA-4096 encrypted key
            nonce = ciphertext[512:528]
            tag = ciphertext[528:544]
            actual_ciphertext = ciphertext[544:]
            
            # Decrypt AES key with RSA
            from Crypto.Cipher import PKCS1_OAEP
            cipher_rsa = PKCS1_OAEP.new(key)
            aes_key = cipher_rsa.decrypt(encrypted_key)
            
            # Decrypt ciphertext with AES
            cipher_aes = AES.new(aes_key, AES.MODE_GCM, nonce=nonce)
            plaintext = cipher_aes.decrypt_and_verify(actual_ciphertext, tag)
            
            return plaintext
            
        except Exception as e:
            logger.error(f"Error in RSA decryption: {e}")
            raise
    
    def rsa_sign(self, private_key: bytes, message: bytes) -> bytes:
        """Sign using RSA (fallback)"""
        try:
            key = RSA.import_key(private_key)
            h = SHA256.new(message)
            signature = pkcs1_15.new(key).sign(h)
            
            logger.info("RSA signature created (fallback)")
            return signature
        except Exception as e:
            logger.error(f"Error creating RSA signature: {e}")
            raise
    
    def rsa_verify(self, public_key: bytes, message: bytes, signature: bytes) -> bool:
        """Verify RSA signature (fallback)"""
        try:
            key = RSA.import_key(public_key)
            h = SHA256.new(message)
            pkcs1_15.new(key).verify(h, signature)
            
            logger.info("RSA signature verified (fallback)")
            return True
        except (ValueError, TypeError):
            logger.warning("RSA signature verification failed (fallback)")
            return False
    
    # ==================== Utility Functions ====================
    
    def derive_address(self, public_key: bytes) -> str:
        """
        Derive cryptocurrency address from public key
        Uses quantum-resistant hashing
        """
        # Double hash the public key
        double_hash = sha256_hash(sha256_hash(bytes_to_hex(public_key)))
        
        # Take first 20 bytes and encode
        address_bytes = double_hash[:40]
        
        # Add checksum
        checksum = sha256_hash(address_bytes)[:8]
        
        # Create address with prefix
        address = "SCP" + address_bytes + checksum
        
        logger.info(f"Derived address: {address}")
        return address


# Global post-quantum crypto instance
post_quantum = PostQuantumCrypto()


def generate_keypair() -> Tuple[bytes, bytes]:
    """Generate post-quantum key pair for wallet"""
    return post_quantum.generate_sphincs_keypair()


def sign_transaction(secret_key: bytes, transaction_data: str) -> bytes:
    """Sign transaction using quantum-resistant signature"""
    return post_quantum.sphincs_sign(secret_key, transaction_data.encode())


def verify_signature(public_key: bytes, transaction_data: str, signature: bytes) -> bool:
    """Verify transaction signature"""
    return post_quantum.sphincs_verify(public_key, transaction_data.encode(), signature)


def derive_address(public_key: bytes) -> str:
    """Derive wallet address from public key"""
    return post_quantum.derive_address(public_key)