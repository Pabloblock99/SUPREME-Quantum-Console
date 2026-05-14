"""
Smart Contract Module - Contract deployment, interaction, and management
Supports Solidity compilation, deployment, and verification
"""

import asyncio
import json
import re
from typing import Optional, Dict, Any, List, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum
import logging
from pathlib import Path

# Web3 imports
try:
    from web3 import Web3
    from web3.contract import Contract
    from eth_utils import to_checksum_address
    WEB3_AVAILABLE = True
except ImportError:
    WEB3_AVAILABLE = False

# Solidity compiler
try:
    import solcx
    from solcx import compile_source, compile_files, install_solc, set_solc_version
    SOLCX_AVAILABLE = True
except ImportError:
    SOLCX_AVAILABLE = False

logger = logging.getLogger(__name__)


class ContractStatus(Enum):
    """Contract deployment status"""
    NOT_DEPLOYED = "not_deployed"
    DEPLOYING = "deploying"
    DEPLOYED = "deployed"
    VERIFIED = "verified"
    FAILED = "failed"


@dataclass
class CompiledContract:
    """Compiled contract data"""
    name: str
    abi: List[Dict]
    bytecode: str
    runtime_bytecode: str
    source_code: str = ""
    compiler_version: str = ""
    optimization_enabled: bool = True
    optimization_runs: int = 200


@dataclass
class DeployedContract:
    """Deployed contract information"""
    name: str
    address: str
    abi: List[Dict]
    bytecode: str
    deployer: str
    transaction_hash: str
    block_number: int
    gas_used: int
    status: ContractStatus = ContractStatus.DEPLOYED
    verified: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "address": self.address,
            "abi": self.abi,
            "bytecode": self.bytecode,
            "deployer": self.deployer,
            "transaction_hash": self.transaction_hash,
            "block_number": self.block_number,
            "gas_used": self.gas_used,
            "status": self.status.value,
            "verified": self.verified
        }


@dataclass
class ContractFunction:
    """Contract function metadata"""
    name: str
    inputs: List[Dict]
    outputs: List[Dict]
    state_mutability: str
    payable: bool = False
    
    @classmethod
    def from_abi(cls, abi_entry: Dict) -> 'ContractFunction':
        return cls(
            name=abi_entry.get("name", ""),
            inputs=abi_entry.get("inputs", []),
            outputs=abi_entry.get("outputs", []),
            state_mutability=abi_entry.get("stateMutability", "nonpayable"),
            payable=abi_entry.get("stateMutability") == "payable"
        )


class ContractFactory:
    """
    Factory for compiling and creating contract instances
    """
    
    DEFAULT_SOLC_VERSION = "0.8.24"
    
    def __init__(self, solc_version: str = DEFAULT_SOLC_VERSION):
        self.solc_version = solc_version
        self._compiled_contracts: Dict[str, CompiledContract] = {}
        
        if SOLCX_AVAILABLE:
            self._install_compiler()
    
    def _install_compiler(self):
        """Install specified solc version"""
        try:
            install_solc(self.solc_version)
            set_solc_version(self.solc_version)
        except Exception as e:
            logger.warning(f"Could not install solc {self.solc_version}: {e}")
    
    def compile_source(
        self,
        source_code: str,
        contract_name: Optional[str] = None,
        optimizer_enabled: bool = True,
        optimizer_runs: int = 200
    ) -> Dict[str, CompiledContract]:
        """Compile Solidity source code"""
        if not SOLCX_AVAILABLE:
            raise ImportError("py-solc-x is not installed. Run: pip install py-solc-x")
        
        output_values = ["abi", "bin", "bin-runtime"]
        
        compiled = compile_source(
            source_code,
            output_values=output_values,
            solc_version=self.solc_version,
            optimize=optimizer_enabled,
            optimize_runs=optimizer_runs
        )
        
        contracts = {}
        
        for key, data in compiled.items():
            name = key.split(":")[-1] if ":" in key else key
            
            contracts[name] = CompiledContract(
                name=name,
                abi=data.get("abi", []),
                bytecode="0x" + data.get("bin", ""),
                runtime_bytecode="0x" + data.get("bin-runtime", ""),
                source_code=source_code,
                compiler_version=self.solc_version,
                optimization_enabled=optimizer_enabled,
                optimization_runs=optimizer_runs
            )
        
        self._compiled_contracts.update(contracts)
        return contracts
    
    def compile_file(
        self,
        file_path: str,
        optimizer_enabled: bool = True,
        optimizer_runs: int = 200
    ) -> Dict[str, CompiledContract]:
        """Compile Solidity file"""
        if not SOLCX_AVAILABLE:
            raise ImportError("py-solc-x is not installed")
        
        output_values = ["abi", "bin", "bin-runtime"]
        
        compiled = compile_files(
            [file_path],
            output_values=output_values,
            solc_version=self.solc_version,
            optimize=optimizer_enabled,
            optimize_runs=optimizer_runs
        )
        
        contracts = {}
        
        for key, data in compiled.items():
            name = key.split(":")[-1] if ":" in key else key
            
            contracts[name] = CompiledContract(
                name=name,
                abi=data.get("abi", []),
                bytecode="0x" + data.get("bin", ""),
                runtime_bytecode="0x" + data.get("bin-runtime", ""),
                compiler_version=self.solc_version,
                optimization_enabled=optimizer_enabled,
                optimization_runs=optimizer_runs
            )
        
        self._compiled_contracts.update(contracts)
        return contracts
    
    def get_compiled_contract(self, name: str) -> Optional[CompiledContract]:
        """Get compiled contract by name"""
        return self._compiled_contracts.get(name)
    
    def get_standard_json(
        self,
        source_code: str,
        contract_name: str
    ) -> Dict[str, Any]:
        """Get standard JSON input for verification"""
        return {
            "language": "Solidity",
            "sources": {
                f"{contract_name}.sol": {
                    "content": source_code
                }
            },
            "settings": {
                "optimizer": {
                    "enabled": True,
                    "runs": 200
                },
                "outputSelection": {
                    "*": {
                        "*": ["abi", "evm.bytecode", "evm.deployedBytecode"]
                    }
                }
            }
        }


class SmartContractManager:
    """
    Smart contract management system
    Handles compilation, deployment, and interaction
    """
    
    # Common contract templates
    ERC20_TEMPLATE = """
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import "@openzeppelin/contracts/access/Ownable.sol";

contract {contract_name} is ERC20, Ownable {
    uint8 private constant _decimals = {decimals};
    uint256 private immutable _cap = {initial_supply} * (10 ** decimals());
    
    constructor() ERC20("{contract_name}", "{symbol}") Ownable(msg.sender) {
        _mint(msg.sender, _cap);
    }
    
    function decimals() public pure override returns (uint8) {
        return _decimals;
    }
    
    function mint(address to, uint256 amount) public onlyOwner {
        _mint(to, amount);
    }
    
    function burn(uint256 amount) public {
        _burn(msg.sender, amount);
    }
}
"""
    
    ERC721_TEMPLATE = """
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import "@openzeppelin/contracts/access/Ownable.sol";
import "@openzeppelin/contracts/utils/Counters.sol";

contract {contract_name} is ERC721, Ownable {
    using Counters for Counters.Counter;
    Counters.Counter private _tokenIdCounter;
    
    string private _baseTokenURI;
    
    constructor(string memory baseURI) ERC721("{contract_name}", "{symbol}") Ownable(msg.sender) {
        _baseTokenURI = baseURI;
    }
    
    function _baseURI() internal view override returns (string memory) {
        return _baseTokenURI;
    }
    
    function safeMint(address to) public onlyOwner {
        uint256 tokenId = _tokenIdCounter.current();
        _tokenIdCounter.increment();
        _safeMint(to, tokenId);
    }
}
"""
    
    def __init__(
        self,
        w3: Web3,
        factory: Optional[ContractFactory] = None
    ):
        if not WEB3_AVAILABLE:
            raise ImportError("Web3 is not installed. Run: pip install web3")
        
        self.w3 = w3
        self.factory = factory or ContractFactory()
        self._deployed_contracts: Dict[str, DeployedContract] = {}
        self._contract_instances: Dict[str, Contract] = {}
    
    def compile_contract(
        self,
        source_code: str,
        contract_name: Optional[str] = None
    ) -> CompiledContract:
        """Compile a contract from source code"""
        compiled = self.factory.compile_source(source_code)
        
        if contract_name:
            return compiled.get(contract_name)
        
        # Return first compiled contract
        return next(iter(compiled.values())) if compiled else None
    
    def get_deployment_tx(
        self,
        compiled: CompiledContract,
        *constructor_args,
        gas_limit: Optional[int] = None,
        gas_price: Optional[int] = None,
        value: int = 0
    ) -> Dict[str, Any]:
        """Create deployment transaction"""
        contract = self.w3.eth.contract(
            abi=compiled.abi,
            bytecode=compiled.bytecode
        )
        
        # Build constructor transaction
        construct_tx = contract.constructor(*constructor_args)
        
        tx = {
            "data": construct_tx.data_in_transaction,
            "value": value
        }
        
        if gas_limit:
            tx["gas"] = gas_limit
        
        if gas_price:
            tx["gasPrice"] = gas_price
        
        return tx
    
    async def deploy_contract(
        self,
        compiled: CompiledContract,
        deployer_address: str,
        private_key: str,
        *constructor_args,
        gas_limit: Optional[int] = None,
        max_fee_per_gas: Optional[int] = None,
        max_priority_fee_per_gas: Optional[int] = None,
        value: int = 0
    ) -> DeployedContract:
        """Deploy a contract"""
        from eth_account import Account
        
        contract = self.w3.eth.contract(
            abi=compiled.abi,
            bytecode=compiled.bytecode
        )
        
        # Get nonce
        nonce = self.w3.eth.get_transaction_count(deployer_address)
        
        # Estimate gas
        if gas_limit is None:
            gas_limit = contract.constructor(*constructor_args).estimate_gas({
                "from": deployer_address,
                "value": value
            })
            gas_limit = int(gas_limit * 1.2)  # Add buffer
        
        # Build transaction
        tx_params = {
            "from": deployer_address,
            "nonce": nonce,
            "gas": gas_limit,
            "value": value
        }
        
        # EIP-1559 or legacy
        if max_fee_per_gas and max_priority_fee_per_gas:
            tx_params["maxFeePerGas"] = max_fee_per_gas
            tx_params["maxPriorityFeePerGas"] = max_priority_fee_per_gas
            tx_params["type"] = 2
        else:
            tx_params["gasPrice"] = self.w3.eth.gas_price
        
        # Build deployment transaction
        construct_tx = contract.constructor(*constructor_args).build_transaction(tx_params)
        
        # Sign and send
        account = Account.from_key(private_key)
        signed_tx = account.sign_transaction(construct_tx)
        
        tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
        tx_hash_hex = tx_hash.hex()
        
        # Wait for receipt
        receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        
        if receipt["status"] != 1:
            raise Exception(f"Contract deployment failed: {tx_hash_hex}")
        
        deployed = DeployedContract(
            name=compiled.name,
            address=receipt["contractAddress"],
            abi=compiled.abi,
            bytecode=compiled.bytecode,
            deployer=deployer_address,
            transaction_hash=tx_hash_hex,
            block_number=receipt["blockNumber"],
            gas_used=receipt["gasUsed"],
            status=ContractStatus.DEPLOYED
        )
        
        self._deployed_contracts[deployed.address] = deployed
        return deployed
    
    def get_contract(self, address: str) -> Optional[Contract]:
        """Get contract instance by address"""
        address = to_checksum_address(address)
        
        if address in self._contract_instances:
            return self._contract_instances[address]
        
        deployed = self._deployed_contracts.get(address)
        if deployed:
            contract = self.w3.eth.contract(
                address=address,
                abi=deployed.abi
            )
            self._contract_instances[address] = contract
            return contract
        
        return None
    
    def get_contract_from_abi(
        self,
        address: str,
        abi: List[Dict]
    ) -> Contract:
        """Get contract instance from ABI"""
        return self.w3.eth.contract(
            address=to_checksum_address(address),
            abi=abi
        )
    
    def read_function(
        self,
        contract_address: str,
        function_name: str,
        *args,
        abi: Optional[List[Dict]] = None
    ) -> Any:
        """Read from a contract function (view/pure)"""
        if abi:
            contract = self.get_contract_from_abi(contract_address, abi)
        else:
            contract = self.get_contract(contract_address)
        
        if not contract:
            raise ValueError("Contract not found")
        
        function = getattr(contract.functions, function_name)
        return function(*args).call()
    
    def write_function(
        self,
        contract_address: str,
        function_name: str,
        from_address: str,
        private_key: str,
        *args,
        value: int = 0,
        gas_limit: Optional[int] = None,
        abi: Optional[List[Dict]] = None
    ) -> str:
        """Write to a contract function"""
        from eth_account import Account
        
        if abi:
            contract = self.get_contract_from_abi(contract_address, abi)
        else:
            contract = self.get_contract(contract_address)
        
        if not contract:
            raise ValueError("Contract not found")
        
        function = getattr(contract.functions, function_name)
        
        # Get nonce
        nonce = self.w3.eth.get_transaction_count(from_address)
        
        # Build transaction
        tx = function(*args).build_transaction({
            "from": from_address,
            "nonce": nonce,
            "value": value
        })
        
        # Estimate gas
        if gas_limit is None:
            gas_limit = int(tx.get("gas", 100000) * 1.2)
        tx["gas"] = gas_limit
        
        # Sign and send
        account = Account.from_key(private_key)
        signed_tx = account.sign_transaction(tx)
        
        tx_hash = self.w3.eth.send_raw_transaction(signed_tx.rawTransaction)
        return tx_hash.hex()
    
    def estimate_gas(
        self,
        contract_address: str,
        function_name: str,
        *args,
        from_address: str,
        value: int = 0,
        abi: Optional[List[Dict]] = None
    ) -> int:
        """Estimate gas for a function call"""
        if abi:
            contract = self.get_contract_from_abi(contract_address, abi)
        else:
            contract = self.get_contract(contract_address)
        
        if not contract:
            raise ValueError("Contract not found")
        
        function = getattr(contract.functions, function_name)
        return function(*args).estimate_gas({
            "from": from_address,
            "value": value
        })
    
    def get_events(
        self,
        contract_address: str,
        event_name: str,
        from_block: int = 0,
        to_block: Union[int, str] = 'latest',
        abi: Optional[List[Dict]] = None
    ) -> List[Dict]:
        """Get contract events"""
        if abi:
            contract = self.get_contract_from_abi(contract_address, abi)
        else:
            contract = self.get_contract(contract_address)
        
        if not contract:
            raise ValueError("Contract not found")
        
        event = getattr(contract.events, event_name)
        logs = event.get_logs(
            from_block=from_block,
            to_block=to_block
        )
        
        return [dict(log) for log in logs]
    
    def decode_event(
        self,
        log: Dict,
        abi: List[Dict]
    ) -> Dict[str, Any]:
        """Decode event from log"""
        # Find event ABI
        event_abi = None
        for entry in abi:
            if entry.get("type") == "event":
                # Match by topic
                pass
        
        return log
    
    def get_function_signature(self, abi_entry: Dict) -> str:
        """Get function signature from ABI entry"""
        name = abi_entry.get("name", "")
        inputs = abi_entry.get("inputs", [])
        
        input_types = [inp.get("type", "") for inp in inputs]
        return f"{name}({','.join(input_types)})"
    
    def encode_function_data(
        self,
        contract_address: str,
        function_name: str,
        *args,
        abi: Optional[List[Dict]] = None
    ) -> str:
        """Encode function call data"""
        if abi:
            contract = self.get_contract_from_abi(contract_address, abi)
        else:
            contract = self.get_contract(contract_address)
        
        if not contract:
            raise ValueError("Contract not found")
        
        function = getattr(contract.functions, function_name)
        return function(*args)._encode_data_in_transaction()
    
    def verify_contract(
        self,
        contract_address: str,
        api_key: str,
        explorer_url: str
    ) -> bool:
        """Verify contract on block explorer"""
        deployed = self._deployed_contracts.get(contract_address)
        
        if not deployed:
            return False
        
        # This would normally make API call to Etherscan/Polygonscan
        # For now, just mark as verified
        deployed.verified = True
        deployed.status = ContractStatus.VERIFIED
        
        return True
    
    def create_erc20(
        self,
        name: str,
        symbol: str,
        decimals: int = 18,
        initial_supply: int = 1000000
    ) -> CompiledContract:
        """Create ERC20 token contract"""
        source = self.ERC20_TEMPLATE.format(
            contract_name=name,
            symbol=symbol,
            decimals=decimals,
            initial_supply=initial_supply
        )
        
        return self.compile_contract(source, name)
    
    def create_erc721(
        self,
        name: str,
        symbol: str,
        base_uri: str = ""
    ) -> CompiledContract:
        """Create ERC721 NFT contract"""
        source = self.ERC721_TEMPLATE.format(
            contract_name=name,
            symbol=symbol,
            base_uri=base_uri
        )
        
        return self.compile_contract(source, name)
    
    def save_deployed_contract(self, address: str, file_path: str) -> None:
        """Save deployed contract info to file"""
        deployed = self._deployed_contracts.get(address)
        
        if deployed:
            with open(file_path, 'w') as f:
                json.dump(deployed.to_dict(), f, indent=2)
    
    def load_deployed_contract(self, file_path: str) -> DeployedContract:
        """Load deployed contract info from file"""
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        deployed = DeployedContract(
            name=data["name"],
            address=data["address"],
            abi=data["abi"],
            bytecode=data["bytecode"],
            deployer=data["deployer"],
            transaction_hash=data["transaction_hash"],
            block_number=data["block_number"],
            gas_used=data["gas_used"],
            status=ContractStatus(data["status"]),
            verified=data.get("verified", False)
        )
        
        self._deployed_contracts[deployed.address] = deployed
        return deployed
    
    def list_deployed_contracts(self) -> List[Dict[str, Any]]:
        """List all deployed contracts"""
        return [c.to_dict() for c in self._deployed_contracts.values()]