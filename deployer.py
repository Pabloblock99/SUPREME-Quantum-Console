"""
Contract Deployer Module - Automated contract deployment
Supports multiple networks, verification, and deployment management
"""

import asyncio
import json
import time
from typing import Optional, Dict, Any, List, Union
from dataclasses import dataclass, field
from enum import Enum
import logging
from pathlib import Path

try:
    from web3 import Web3
    from eth_account import Account
    from eth_utils import to_checksum_address
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False

logger = logging.getLogger(__name__)


class DeploymentStatus(Enum):
    """Deployment status"""
    PENDING = "pending"
    PREPARING = "preparing"
    DEPLOYING = "deploying"
    CONFIRMING = "confirming"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class DeploymentConfig:
    """Deployment configuration"""
    network: str
    rpc_url: str
    chain_id: int
    private_key: str
    explorer_api_key: Optional[str] = None
    explorer_url: Optional[str] = None
    
    # Gas settings
    gas_multiplier: float = 1.0
    max_fee_per_gas: Optional[int] = None
    max_priority_fee_per_gas: Optional[int] = None
    
    # Confirmation settings
    confirmations: int = 3
    timeout: int = 600
    
    # Verification settings
    verify: bool = True
    compiler_version: str = "0.8.24"
    optimizer_enabled: bool = True
    optimizer_runs: int = 200


@dataclass
class DeploymentResult:
    """Result of a contract deployment"""
    contract_name: str
    address: str
    transaction_hash: str
    block_number: int
    gas_used: int
    deployer: str
    status: DeploymentStatus
    deployment_time: float
    network: str
    abi: List[Dict] = field(default_factory=list)
    verified: bool = False
    explorer_url: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "contract_name": self.contract_name,
            "address": self.address,
            "transaction_hash": self.transaction_hash,
            "block_number": self.block_number,
            "gas_used": self.gas_used,
            "deployer": self.deployer,
            "status": self.status.value,
            "deployment_time": self.deployment_time,
            "network": self.network,
            "verified": self.verified,
            "explorer_url": self.explorer_url
        }


@dataclass
class MultiDeployResult:
    """Result of multi-contract deployment"""
    deployments: List[DeploymentResult]
    total_gas: int
    total_time: float
    success: bool
    
    @property
    def contract_addresses(self) -> Dict[str, str]:
        return {d.contract_name: d.address for d in self.deployments}


class ContractDeployer:
    """
    Automated contract deployment system
    """
    
    def __init__(self, w3: Web3, config: DeploymentConfig):
        if not WEB3_AVAILABLE:
            raise ImportError("Web3 is not installed")
        
        self.w3 = w3
        self.config = config
        self._deployments: Dict[str, DeploymentResult] = {}
        self._deployer_address: Optional[str] = None
    
    @property
    def deployer_address(self) -> str:
        """Get deployer address from private key"""
        if self._deployer_address is None:
            account = Account.from_key(self.config.private_key)
            self._deployer_address = account.address
        return self._deployer_address
    
    def get_nonce(self) -> int:
        """Get current nonce for deployer"""
        return self.w3.eth.get_transaction_count(self.deployer_address)
    
    def estimate_gas(self, bytecode: str, constructor_args: bytes = b"") -> int:
        """Estimate gas for deployment"""
        data = bytecode + constructor_args.hex() if constructor_args else bytecode
        
        gas = self.w3.eth.estimate_gas({
            "from": self.deployer_address,
            "data": data
        })
        
        return int(gas * self.config.gas_multiplier)
    
    def get_gas_params(self) -> Dict[str, int]:
        """Get current gas parameters"""
        if self.config.max_fee_per_gas and self.config.max_priority_fee_per_gas:
            return {
                "maxFeePerGas": self.config.max_fee_per_gas,
                "maxPriorityFeePerGas": self.config.max_priority_fee_per_gas,
                "type": 2
            }
        
        try:
            base_fee = self.w3.eth.get_block('latest').get('baseFeePerGas', 0)
            priority_fee = self.w3.eth.max_priority_fee
            
            return {
                "maxFeePerGas": int(base_fee * 2 + priority_fee),
                "maxPriorityFeePerGas": priority_fee,
                "type": 2
            }
        except Exception:
            return {"gasPrice": int(self.w3.eth.gas_price * self.config.gas_multiplier)}
    
    async def deploy(
        self,
        contract_name: str,
        bytecode: str,
        abi: List[Dict],
        constructor_args: List[Any] = None,
        value: int = 0
    ) -> DeploymentResult:
        """
        Deploy a single contract
        """
        start_time = time.time()
        
        logger.info(f"Deploying {contract_name}...")
        
        try:
            # Create contract object
            contract = self.w3.eth.contract(abi=abi, bytecode=bytecode)
            
            # Build constructor
            if constructor_args:
                constructor = contract.constructor(*constructor_args)
            else:
                constructor = contract.constructor()
            
            # Build transaction
            nonce = self.get_nonce()
            gas_params = self.get_gas_params()
            
            tx = {
                "from": self.deployer_address,
                "nonce": nonce,
                "value": value,
                **gas_params
            }
            
            # Estimate gas
            try:
                estimated_gas = constructor.estimate_gas(tx)
                tx["gas"] = int(estimated_gas * 1.2)
            except Exception as e:
                logger.warning(f"Gas estimation failed: {e}, using default")
                tx["gas"] = 3000000
            
            # Build final transaction
            tx = constructor.build_transaction(tx)
            
            # Sign transaction
            account = Account.from_key(self.config.private_key)
            signed_tx = account.sign_transaction(tx)
            
            # Send transaction
            tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
            tx_hash_hex = tx_hash.hex()
            
            logger.info(f"Transaction sent: {tx_hash_hex}")
            
            # Wait for confirmation
            receipt = self.w3.eth.wait_for_transaction_receipt(
                tx_hash,
                timeout=self.config.timeout
            )
            
            if receipt["status"] != 1:
                raise Exception(f"Transaction failed: {tx_hash_hex}")
            
            # Wait for additional confirmations
            if self.config.confirmations > 1:
                target_block = receipt["blockNumber"] + self.config.confirmations - 1
                while self.w3.eth.block_number < target_block:
                    await asyncio.sleep(2)
            
            deployment_time = time.time() - start_time
            
            result = DeploymentResult(
                contract_name=contract_name,
                address=receipt["contractAddress"],
                transaction_hash=tx_hash_hex,
                block_number=receipt["blockNumber"],
                gas_used=receipt["gasUsed"],
                deployer=self.deployer_address,
                status=DeploymentStatus.COMPLETED,
                deployment_time=deployment_time,
                network=self.config.network,
                abi=abi,
                explorer_url=self._get_explorer_url(receipt["contractAddress"])
            )
            
            self._deployments[contract_name] = result
            logger.info(f"Deployed {contract_name} at {result.address}")
            
            return result
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            return DeploymentResult(
                contract_name=contract_name,
                address="",
                transaction_hash="",
                block_number=0,
                gas_used=0,
                deployer=self.deployer_address,
                status=DeploymentStatus.FAILED,
                deployment_time=time.time() - start_time,
                network=self.config.network
            )
    
    async def deploy_multiple(
        self,
        contracts: List[Dict[str, Any]]
    ) -> MultiDeployResult:
        """
        Deploy multiple contracts in sequence
        """
        start_time = time.time()
        deployments = []
        total_gas = 0
        
        for contract in contracts:
            result = await self.deploy(
                contract_name=contract["name"],
                bytecode=contract["bytecode"],
                abi=contract["abi"],
                constructor_args=contract.get("constructor_args"),
                value=contract.get("value", 0)
            )
            
            deployments.append(result)
            total_gas += result.gas_used
            
            if result.status == DeploymentStatus.FAILED:
                return MultiDeployResult(
                    deployments=deployments,
                    total_gas=total_gas,
                    total_time=time.time() - start_time,
                    success=False
                )
        
        return MultiDeployResult(
            deployments=deployments,
            total_gas=total_gas,
            total_time=time.time() - start_time,
            success=True
        )
    
    async def deploy_with_proxy(
        self,
        implementation_bytecode: str,
        implementation_abi: List[Dict],
        proxy_abi: List[Dict],
        initializer_data: str = "0x",
        proxy_type: str = "uups"
    ) -> Dict[str, DeploymentResult]:
        """
        Deploy contract with upgradeable proxy
        """
        results = {}
        
        # Deploy implementation
        impl_result = await self.deploy(
            contract_name="Implementation",
            bytecode=implementation_bytecode,
            abi=implementation_abi
        )
        
        results["implementation"] = impl_result
        
        if impl_result.status != DeploymentStatus.COMPLETED:
            return results
        
        # Deploy proxy (simplified - use OpenZeppelin's proxy in production)
        proxy_bytecode = self._get_proxy_bytecode(proxy_type, impl_result.address, initializer_data)
        
        proxy_result = await self.deploy(
            contract_name="Proxy",
            bytecode=proxy_bytecode,
            abi=proxy_abi
        )
        
        results["proxy"] = proxy_result
        
        return results
    
    def _get_proxy_bytecode(self, proxy_type: str, implementation: str, initializer: str) -> str:
        """Get proxy bytecode (simplified)"""
        # In production, use OpenZeppelin's hardhat-upgrades or similar
        return "0x"  # Placeholder
    
    def _get_explorer_url(self, address: str) -> Optional[str]:
        """Get block explorer URL for address"""
        if self.config.explorer_url:
            return f"{self.config.explorer_url}/address/{address}"
        return None
    
    def get_deployment(self, contract_name: str) -> Optional[DeploymentResult]:
        """Get deployment result by contract name"""
        return self._deployments.get(contract_name)
    
    def save_deployment(self, contract_name: str, file_path: str) -> None:
        """Save deployment to file"""
        result = self.get_deployment(contract_name)
        if result:
            with open(file_path, 'w') as f:
                json.dump(result.to_dict(), f, indent=2)
    
    def load_deployment(self, file_path: str) -> DeploymentResult:
        """Load deployment from file"""
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        return DeploymentResult(
            contract_name=data["contract_name"],
            address=data["address"],
            transaction_hash=data["transaction_hash"],
            block_number=data["block_number"],
            gas_used=data["gas_used"],
            deployer=data["deployer"],
            status=DeploymentStatus(data["status"]),
            deployment_time=data["deployment_time"],
            network=data["network"],
            verified=data.get("verified", False),
            explorer_url=data.get("explorer_url")
        )
    
    def list_deployments(self) -> List[Dict[str, Any]]:
        """List all deployments"""
        return [d.to_dict() for d in self._deployments.values()]
    
    def get_deployment_summary(self) -> Dict[str, Any]:
        """Get summary of all deployments"""
        return {
            "total_deployments": len(self._deployments),
            "successful": sum(1 for d in self._deployments.values() if d.status == DeploymentStatus.COMPLETED),
            "failed": sum(1 for d in self._deployments.values() if d.status == DeploymentStatus.FAILED),
            "total_gas": sum(d.gas_used for d in self._deployments.values()),
            "network": self.config.network,
            "deployer": self.deployer_address
        }
    
    async def verify_deployment(
        self,
        contract_name: str,
        source_code: str,
        api_key: str
    ) -> bool:
        """
        Verify deployed contract on block explorer
        """
        from .verifier import ContractVerifier
        
        result = self.get_deployment(contract_name)
        if not result:
            return False
        
        verifier = ContractVerifier(
            api_key=api_key,
            explorer_url=self.config.explorer_url
        )
        
        verification = await verifier.verify(
            address=result.address,
            source_code=source_code,
            contract_name=contract_name,
            compiler_version=self.config.compiler_version,
            optimizer_enabled=self.config.optimizer_enabled,
            optimizer_runs=self.config.optimizer_runs
        )
        
        if verification.success:
            result.verified = True
            result.status = DeploymentStatus.COMPLETED
        
        return verification.success