"""
Configuration Manager - Central configuration management
"""

import os
import json
import yaml
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from pathlib import Path
import logging
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


@dataclass
class NetworkSettings:
    """Network configuration settings"""
    name: str
    chain_id: int
    rpc_url: str
    explorer_url: Optional[str] = None
    explorer_api_key: Optional[str] = None
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'NetworkSettings':
        return cls(
            name=data.get('name', ''),
            chain_id=data.get('chain_id', 1),
            rpc_url=data.get('rpc_url', ''),
            explorer_url=data.get('explorer_url'),
            explorer_api_key=data.get('explorer_api_key')
        )


@dataclass
class QuantumSettings:
    """Quantum computing settings"""
    default_backend: str = "aer_simulator"
    shots: int = 1024
    optimization_level: int = 3
    ibm_token: Optional[str] = None
    instance: str = "ibm-q/open/main"


@dataclass
class DeploymentSettings:
    """Deployment settings"""
    confirmations: int = 3
    max_fee_per_gas: int = 100000000000
    max_priority_fee_per_gas: int = 2000000000
    verify_contracts: bool = True
    compiler_version: str = "0.8.24"


@dataclass
class TestingSettings:
    """Testing settings"""
    default_framework: str = "pytest"
    coverage_threshold: int = 80
    fuzz_runs: int = 1000
    gas_reporting: bool = True


@dataclass
class SecuritySettings:
    """Security settings"""
    slither_enabled: bool = True
    mythril_enabled: bool = False
    echidna_enabled: bool = False


@dataclass
class LoggingSettings:
    """Logging settings"""
    level: str = "INFO"
    file: str = "logs/console.log"
    rotation: str = "100 MB"
    retention: str = "30 days"


@dataclass
class AppConfig:
    """Complete application configuration"""
    project_name: str = "QuantumCryptoConsole"
    version: str = "1.0.0"
    
    # Environment
    environment: str = "development"
    debug: bool = False
    
    # Network settings
    networks: Dict[str, NetworkSettings] = field(default_factory=dict)
    default_network: str = "local"
    
    # Module settings
    quantum: QuantumSettings = field(default_factory=QuantumSettings)
    deployment: DeploymentSettings = field(default_factory=DeploymentSettings)
    testing: TestingSettings = field(default_factory=TestingSettings)
    security: SecuritySettings = field(default_factory=SecuritySettings)
    logging: LoggingSettings = field(default_factory=LoggingSettings)
    
    # Secrets
    private_keys: Dict[str, str] = field(default_factory=dict)
    api_keys: Dict[str, str] = field(default_factory=dict)


class ConfigManager:
    """
    Central configuration management
    """
    
    DEFAULT_CONFIG_PATH = "config/settings.yaml"
    ENV_FILE = ".env"
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = Path(config_path or self.DEFAULT_CONFIG_PATH)
        self._config: Optional[AppConfig] = None
        self._env_loaded = False
    
    def load(self) -> AppConfig:
        """Load configuration from file and environment"""
        # Load environment variables
        self._load_env()
        
        # Load YAML config
        config_data = self._load_yaml()
        
        # Build AppConfig
        self._config = self._build_config(config_data)
        
        return self._config
    
    def _load_env(self) -> None:
        """Load environment variables from .env file"""
        if self._env_loaded:
            return
        
        env_path = Path(self.ENV_FILE)
        if env_path.exists():
            load_dotenv(env_path)
        
        self._env_loaded = True
    
    def _load_yaml(self) -> Dict[str, Any]:
        """Load YAML configuration file"""
        if not self.config_path.exists():
            logger.warning(f"Config file not found: {self.config_path}")
            return {}
        
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f) or {}
    
    def _build_config(self, data: Dict[str, Any]) -> AppConfig:
        """Build AppConfig from dictionary"""
        # Parse networks
        networks = {}
        for name, net_data in data.get('blockchain', {}).get('networks', {}).items():
            # Substitute environment variables
            net_data = self._substitute_env_vars(net_data)
            networks[name] = NetworkSettings.from_dict(net_data)
        
        # Parse quantum settings
        quantum_data = data.get('quantum', {})
        quantum = QuantumSettings(
            default_backend=quantum_data.get('default_backend', 'aer_simulator'),
            shots=quantum_data.get('shots', 1024),
            optimization_level=quantum_data.get('optimization_level', 3),
            ibm_token=os.getenv('IBM_QUANTUM_TOKEN'),
            instance=quantum_data.get('ibm_quantum', {}).get('instance', 'ibm-q/open/main')
        )
        
        # Parse deployment settings
        deployment_data = data.get('deployment', {})
        deployment = DeploymentSettings(
            confirmations=deployment_data.get('confirmations', 3),
            max_fee_per_gas=deployment_data.get('max_fee_per_gas', 100000000000),
            max_priority_fee_per_gas=deployment_data.get('max_priority_fee_per_gas', 2000000000),
            verify_contracts=deployment_data.get('verify', True),
            compiler_version=data.get('contracts', {}).get('compiler_version', '0.8.24')
        )
        
        # Parse testing settings
        testing_data = data.get('testing', {})
        testing = TestingSettings(
            default_framework=testing_data.get('default_framework', 'pytest'),
            coverage_threshold=testing_data.get('coverage_threshold', 80),
            fuzz_runs=testing_data.get('fuzz_runs', 1000),
            gas_reporting=testing_data.get('gas_reporting', {}).get('enabled', True)
        )
        
        # Parse security settings
        security_data = data.get('security', {})
        security = SecuritySettings(
            slither_enabled=security_data.get('slither', {}).get('enabled', True),
            mythril_enabled=security_data.get('mythril', {}).get('enabled', False),
            echidna_enabled=security_data.get('echidna', {}).get('enabled', False)
        )
        
        # Parse logging settings
        logging_data = data.get('monitoring', {}).get('logging', {})
        log_settings = LoggingSettings(
            level=logging_data.get('level', 'INFO'),
            file=logging_data.get('file', 'logs/console.log'),
            rotation=logging_data.get('rotation', '100 MB'),
            retention=logging_data.get('retention', '30 days')
        )
        
        # Parse secrets from environment
        private_keys = {
            'dev': os.getenv('DEV_PRIVATE_KEY', ''),
            'deployer': os.getenv('DEPLOYER_PRIVATE_KEY', '')
        }
        
        api_keys = {
            'etherscan': os.getenv('ETHERSCAN_API_KEY', ''),
            'polygonscan': os.getenv('POLYGONSCAN_API_KEY', ''),
            'arbiscan': os.getenv('ARBISCAN_API_KEY', ''),
            'infura': os.getenv('INFURA_API_KEY', ''),
            'alchemy': os.getenv('ALCHEMY_API_KEY', '')
        }
        
        return AppConfig(
            project_name=data.get('project', {}).get('name', 'QuantumCryptoConsole'),
            version=data.get('project', {}).get('version', '1.0.0'),
            environment=os.getenv('ENVIRONMENT', 'development'),
            debug=os.getenv('DEBUG', 'false').lower() == 'true',
            networks=networks,
            default_network=data.get('blockchain', {}).get('default_network', 'local'),
            quantum=quantum,
            deployment=deployment,
            testing=testing,
            security=security,
            logging=log_settings,
            private_keys=private_keys,
            api_keys=api_keys
        )
    
    def _substitute_env_vars(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Substitute environment variables in configuration values"""
        result = {}
        
        for key, value in data.items():
            if isinstance(value, str) and value.startswith('${') and value.endswith('}'):
                # Extract env var name
                env_var = value[2:-1]
                result[key] = os.getenv(env_var, '')
            elif isinstance(value, dict):
                result[key] = self._substitute_env_vars(value)
            else:
                result[key] = value
        
        return result
    
    @property
    def config(self) -> AppConfig:
        """Get current configuration"""
        if self._config is None:
            self.load()
        return self._config
    
    def get_network(self, name: str) -> Optional[NetworkSettings]:
        """Get network configuration by name"""
        return self.config.networks.get(name)
    
    def get_api_key(self, service: str) -> Optional[str]:
        """Get API key for a service"""
        return self.config.api_keys.get(service)
    
    def get_private_key(self, name: str = 'dev') -> Optional[str]:
        """Get private key by name"""
        return self.config.private_keys.get(name)
    
    def save(self, path: Optional[str] = None) -> None:
        """Save configuration to file"""
        save_path = Path(path or self.config_path)
        
        data = {
            'project': {
                'name': self.config.project_name,
                'version': self.config.version
            },
            'blockchain': {
                'default_network': self.config.default_network,
                'networks': {
                    name: {
                        'name': net.name,
                        'chain_id': net.chain_id,
                        'rpc_url': net.rpc_url,
                        'explorer_url': net.explorer_url
                    }
                    for name, net in self.config.networks.items()
                }
            },
            'quantum': {
                'default_backend': self.config.quantum.default_backend,
                'shots': self.config.quantum.shots,
                'optimization_level': self.config.quantum.optimization_level
            },
            'deployment': {
                'confirmations': self.config.deployment.confirmations,
                'max_fee_per_gas': self.config.deployment.max_fee_per_gas,
                'max_priority_fee_per_gas': self.config.deployment.max_priority_fee_per_gas
            },
            'testing': {
                'default_framework': self.config.testing.default_framework,
                'coverage_threshold': self.config.testing.coverage_threshold
            }
        }
        
        with open(save_path, 'w') as f:
            yaml.dump(data, f, default_flow_style=False)
    
    def update(self, updates: Dict[str, Any]) -> None:
        """Update configuration values"""
        # This would update specific config values
        pass
    
    def validate(self) -> List[str]:
        """Validate configuration and return list of errors"""
        errors = []
        
        # Check required fields
        if not self.config.networks:
            errors.append("No networks configured")
        
        # Check API keys for production
        if self.config.environment == 'production':
            if not self.config.api_keys.get('etherscan'):
                errors.append("Etherscan API key required for production")
        
        return errors
    
    def get_summary(self) -> Dict[str, Any]:
        """Get configuration summary"""
        return {
            "project": self.config.project_name,
            "version": self.config.version,
            "environment": self.config.environment,
            "networks": list(self.config.networks.keys()),
            "default_network": self.config.default_network,
            "quantum_backend": self.config.quantum.default_backend,
            "debug_mode": self.config.debug
        }