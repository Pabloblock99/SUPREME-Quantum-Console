"""
Contract Verifier Module - Verify contracts on block explorers
Supports Etherscan, Polygonscan, Arbiscan, and other Etherscan-compatible explorers
"""

import asyncio
import json
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from enum import Enum
import logging
import hashlib
from pathlib import Path

try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False

logger = logging.getLogger(__name__)


class VerificationStatus(Enum):
    """Verification status"""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    ALREADY_VERIFIED = "already_verified"


@dataclass
class VerificationResult:
    """Result of contract verification"""
    address: str
    contract_name: str
    status: VerificationStatus
    message: str = ""
    explorer_url: Optional[str] = None
    guid: Optional[str] = None
    
    @property
    def success(self) -> bool:
        return self.status in [VerificationStatus.SUCCESS, VerificationStatus.ALREADY_VERIFIED]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "address": self.address,
            "contract_name": self.contract_name,
            "status": self.status.value,
            "message": self.message,
            "explorer_url": self.explorer_url,
            "guid": self.guid
        }


@dataclass
class StandardJsonInput:
    """Solidity standard JSON input"""
    language: str = "Solidity"
    sources: Dict[str, Dict[str, str]] = field(default_factory=dict)
    settings: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "language": self.language,
            "sources": self.sources,
            "settings": self.settings
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict())


class ContractVerifier:
    """
    Verify contracts on block explorers
    """
    
    # Explorer API URLs
    EXPLORER_APIS = {
        "ethereum": "https://api.etherscan.io/api",
        "sepolia": "https://api-sepolia.etherscan.io/api",
        "goerli": "https://api-goerli.etherscan.io/api",
        "polygon": "https://api.polygonscan.com/api",
        "mumbai": "https://api-testnet.polygonscan.com/api",
        "arbitrum": "https://api.arbiscan.io/api",
        "arbitrum_sepolia": "https://api-sepolia.arbiscan.io/api",
        "optimism": "https://api-optimistic.etherscan.io/api",
        "optimism_sepolia": "https://api-sepolia-optimistic.etherscan.io/api",
        "base": "https://api.basescan.org/api",
        "base_sepolia": "https://api-sepolia.basescan.org/api",
        "bsc": "https://api.bscscan.com/api",
        "bsc_testnet": "https://api-testnet.bscscan.com/api"
    }
    
    def __init__(self, api_key: str, explorer_url: str = None, network: str = "ethereum"):
        self.api_key = api_key
        self.explorer_url = explorer_url
        self.network = network.lower()
        self._api_url = self._get_api_url()
    
    def _get_api_url(self) -> str:
        """Get API URL for network"""
        # Direct mapping
        if self.network in self.EXPLORER_APIS:
            return self.EXPLORER_APIS[self.network]
        
        # Try to find matching network
        for key, url in self.EXPLORER_APIS.items():
            if key in self.network or self.network in key:
                return url
        
        # Default to Etherscan
        return self.EXPLORER_APIS["ethereum"]
    
    async def verify(
        self,
        address: str,
        source_code: str,
        contract_name: str,
        compiler_version: str = "v0.8.24",
        optimizer_enabled: bool = True,
        optimizer_runs: int = 200,
        constructor_args: str = "",
        license_type: int = 1
    ) -> VerificationResult:
        """
        Verify contract on block explorer
        """
        if not AIOHTTP_AVAILABLE:
            raise ImportError("aiohttp is required for verification")
        
        # Prepare the verification request
        payload = {
            "module": "contract",
            "action": "verifysourcecode",
            "apikey": self.api_key,
            "contractaddress": address,
            "sourceCode": source_code,
            "codeformat": "solidity-single-file",
            "contractname": contract_name,
            "compilerversion": compiler_version if compiler_version.startswith("v") else f"v{compiler_version}",
            "optimizationUsed": 1 if optimizer_enabled else 0,
            "runs": optimizer_runs,
            "constructorArguements": constructor_args.replace("0x", ""),
            "licenseType": license_type
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self._api_url, data=payload) as response:
                    result = await response.json()
            
            if result.get("status") == "1":
                guid = result.get("result")
                
                # Check verification status
                return await self._check_status(guid, address, contract_name)
            else:
                message = result.get("result", result.get("message", "Unknown error"))
                
                if "already verified" in message.lower():
                    return VerificationResult(
                        address=address,
                        contract_name=contract_name,
                        status=VerificationStatus.ALREADY_VERIFIED,
                        message=message,
                        explorer_url=self._get_explorer_url(address)
                    )
                
                return VerificationResult(
                    address=address,
                    contract_name=contract_name,
                    status=VerificationStatus.FAILED,
                    message=message
                )
                
        except Exception as e:
            logger.error(f"Verification error: {e}")
            return VerificationResult(
                address=address,
                contract_name=contract_name,
                status=VerificationStatus.FAILED,
                message=str(e)
            )
    
    async def verify_with_standard_json(
        self,
        address: str,
        standard_json: Dict[str, Any],
        contract_name: str,
        compiler_version: str = "v0.8.24",
        constructor_args: str = ""
    ) -> VerificationResult:
        """
        Verify contract using standard JSON input
        """
        if not AIOHTTP_AVAILABLE:
            raise ImportError("aiohttp is required for verification")
        
        payload = {
            "module": "contract",
            "action": "verifysourcecode",
            "apikey": self.api_key,
            "contractaddress": address,
            "sourceCode": json.dumps(standard_json),
            "codeformat": "solidity-standard-json-input",
            "contractname": contract_name,
            "compilerversion": compiler_version if compiler_version.startswith("v") else f"v{compiler_version}",
            "constructorArguements": constructor_args.replace("0x", "")
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(self._api_url, data=payload) as response:
                    result = await response.json()
            
            if result.get("status") == "1":
                guid = result.get("result")
                return await self._check_status(guid, address, contract_name)
            else:
                return VerificationResult(
                    address=address,
                    contract_name=contract_name,
                    status=VerificationStatus.FAILED,
                    message=result.get("result", "Unknown error")
                )
                
        except Exception as e:
            return VerificationResult(
                address=address,
                contract_name=contract_name,
                status=VerificationStatus.FAILED,
                message=str(e)
            )
    
    async def _check_status(
        self,
        guid: str,
        address: str,
        contract_name: str
    ) -> VerificationResult:
        """Check verification status"""
        if not AIOHTTP_AVAILABLE:
            raise ImportError("aiohttp is required")
        
        # Wait for processing
        await asyncio.sleep(5)
        
        payload = {
            "module": "contract",
            "action": "checkverifystatus",
            "apikey": self.api_key,
            "guid": guid
        }
        
        max_attempts = 10
        for attempt in range(max_attempts):
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.get(self._api_url, params=payload) as response:
                        result = await response.json()
                
                status = result.get("result", "").lower()
                
                if "pass" in status:
                    return VerificationResult(
                        address=address,
                        contract_name=contract_name,
                        status=VerificationStatus.SUCCESS,
                        message="Contract verified successfully",
                        explorer_url=self._get_explorer_url(address),
                        guid=guid
                    )
                elif "fail" in status:
                    return VerificationResult(
                        address=address,
                        contract_name=contract_name,
                        status=VerificationStatus.FAILED,
                        message=result.get("result", "Verification failed")
                    )
                
                # Still pending
                await asyncio.sleep(3)
                
            except Exception as e:
                logger.warning(f"Status check error: {e}")
                await asyncio.sleep(3)
        
        return VerificationResult(
            address=address,
            contract_name=contract_name,
            status=VerificationStatus.PENDING,
            message="Verification still pending",
            guid=guid
        )
    
    async def verify_multiple(
        self,
        contracts: List[Dict[str, Any]]
    ) -> List[VerificationResult]:
        """Verify multiple contracts"""
        results = []
        
        for contract in contracts:
            result = await self.verify(
                address=contract["address"],
                source_code=contract["source_code"],
                contract_name=contract["name"],
                compiler_version=contract.get("compiler_version", "v0.8.24"),
                optimizer_enabled=contract.get("optimizer_enabled", True),
                optimizer_runs=contract.get("optimizer_runs", 200),
                constructor_args=contract.get("constructor_args", "")
            )
            results.append(result)
        
        return results
    
    async def get_contract_info(self, address: str) -> Optional[Dict[str, Any]]:
        """Get verified contract info from explorer"""
        if not AIOHTTP_AVAILABLE:
            raise ImportError("aiohttp is required")
        
        payload = {
            "module": "contract",
            "action": "getsourcecode",
            "apikey": self.api_key,
            "address": address
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self._api_url, params=payload) as response:
                    result = await response.json()
            
            if result.get("status") == "1":
                data = result.get("result", [{}])[0]
                return {
                    "address": address,
                    "name": data.get("ContractName"),
                    "compiler": data.get("CompilerVersion"),
                    "optimizer": data.get("OptimizationUsed") == "1",
                    "runs": int(data.get("Runs", 200)),
                    "source_code": data.get("SourceCode"),
                    "abi": data.get("ABI"),
                    "verified": True
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Get contract info error: {e}")
            return None
    
    async def check_verification(self, address: str) -> bool:
        """Check if contract is verified"""
        info = await self.get_contract_info(address)
        return info is not None and info.get("verified", False)
    
    def _get_explorer_url(self, address: str) -> str:
        """Get explorer URL for contract"""
        if self.explorer_url:
            return f"{self.explorer_url}/address/{address}#code"
        
        # Default URLs
        explorer_bases = {
            "ethereum": "https://etherscan.io",
            "sepolia": "https://sepolia.etherscan.io",
            "polygon": "https://polygonscan.com",
            "arbitrum": "https://arbiscan.io",
            "optimism": "https://optimistic.etherscan.io",
            "base": "https://basescan.org"
        }
        
        base = explorer_bases.get(self.network, "https://etherscan.io")
        return f"{base}/address/{address}#code"
    
    def create_standard_json(
        self,
        source_files: Dict[str, str],
        optimizer_enabled: bool = True,
        optimizer_runs: int = 200,
        remappings: List[str] = None,
        libraries: Dict[str, str] = None
    ) -> Dict[str, Any]:
        """Create standard JSON input from source files"""
        sources = {}
        for path, content in source_files.items():
            sources[path] = {"content": content}
        
        settings = {
            "optimizer": {
                "enabled": optimizer_enabled,
                "runs": optimizer_runs
            },
            "outputSelection": {
                "*": {
                    "*": ["abi", "evm.bytecode", "evm.deployedBytecode"]
                }
            }
        }
        
        if remappings:
            settings["remappings"] = remappings
        
        if libraries:
            settings["libraries"] = libraries
        
        return {
            "language": "Solidity",
            "sources": sources,
            "settings": settings
        }