# Quantum Cryptocurrency Console

A comprehensive, fully-automated toolkit for quantum-enhanced cryptocurrency development, testing, debugging, and deployment to mainnet.

## Features

### 🔬 Quantum Computing Integration
- **Multi-backend support**: Qiskit, Cirq, PennyLane
- **Quantum Random Number Generator (QRNG)**: Secure random number generation using quantum mechanics
- **Quantum Key Distribution (QKD)**: BB84 and E91 protocol simulation
- **Pre-built Quantum Circuits**: Grover's search, quantum hashing, commitment schemes

### ⛓️ Blockchain & Web3
- **Multi-network support**: Ethereum, Polygon, Arbitrum, Optimism, Base, and custom networks
- **Wallet Management**: Create, import, and manage HD wallets
- **Smart Contract Interaction**: Compile, deploy, and interact with Solidity contracts
- **Transaction Management**: EIP-1559 transactions, gas estimation, batch operations

### 🧪 Testing & Security
- **Automated Testing Framework**: pytest integration with async support
- **Contract Testing**: ERC20/ERC721 compliance testing, gas reporting
- **Security Analysis**: Vulnerability detection, static analysis
- **Fuzz Testing**: Automated fuzz testing for smart contracts

### 🚀 Deployment & Automation
- **One-click Deployment**: Deploy to testnet or mainnet
- **Contract Verification**: Automated verification on Etherscan, Polygonscan
- **CI/CD Pipeline**: GitHub Actions workflow included
- **Batch Operations**: Deploy multiple contracts in sequence

### 📊 Dashboard & Monitoring
- **Web Dashboard**: Real-time monitoring interface
- **Interactive CLI**: Full-featured command-line console
- **Logging System**: Comprehensive logging with multiple output formats
- **Notification System**: Slack, Discord, Telegram, Email, Webhooks

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd quantum_crypto_console

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

## Quick Start

### Interactive Console

```bash
# Start the interactive console
python -m quantum_crypto_console

# Or with a custom config
python -m quantum_crypto_console --config config/settings.yaml
```

### Web Dashboard

```bash
# Start the web dashboard
python -m quantum_crypto_console --web --port 8080
```

### Command Line

```bash
# Generate quantum random numbers
python -m quantum_crypto_console -c "quantum rng 256"

# Deploy a contract
python -m quantum_crypto_console deploy contracts/MyContract.sol --network sepolia

# Run security audit
python -m quantum_crypto_console audit contracts/ --report audit.json

# Generate quantum keys
python -m quantum_crypto_console keys --protocol bb84 --length 256
```

## Usage Examples

### Quantum Operations

```python
from quantum_crypto_console import QuantumRNG, QuantumKeyDistribution

# Generate quantum random numbers
rng = QuantumRNG()
random_bytes = rng.generate(32)
print(f"Random: {random_bytes.hex()}")

# Simulate BB84 key distribution
qkd = QuantumKeyDistribution()
result = qkd.simulate_bb84(256)
print(f"QBER: {result['qber']}, Secure: {result['secure']}")
```

### Blockchain Operations

```python
from quantum_crypto_console import Web3Manager, WalletManager

# Connect to network
web3 = Web3Manager(network="ethereum")
print(f"Block: {web3.w3.eth.block_number}")

# Create wallet
wallet = WalletManager()
new_wallet = wallet.create_wallet()
print(f"Address: {new_wallet.address}")
```

### Contract Deployment

```python
from quantum_crypto_console import ContractDeployer

deployer = ContractDeployer()
result = await deployer.deploy(
    "MyContract",
    network="sepolia",
    constructor_args=["arg1", 100]
)
print(f"Deployed at: {result['address']}")
```

### Security Analysis

```python
from quantum_crypto_console import SecurityAnalyzer

analyzer = SecurityAnalyzer()
result = analyzer.analyze("contracts/MyContract.sol")
for issue in result['issues']:
    print(f"[{issue['severity']}] {issue['title']}")
```

## Configuration

Create a `settings.yaml` file:

```yaml
quantum:
  default_backend: qiskit
  max_qubits: 20
  shots: 1024

blockchain:
  networks:
    ethereum:
      rpc_url: ${ETHEREUM_RPC_URL}
      chain_id: 1
    sepolia:
      rpc_url: ${SEPOLIA_RPC_URL}
      chain_id: 11155111

deployment:
  default_network: sepolia
  verify_contracts: true
  explorer_api_key: ${ETHERSCAN_API_KEY}

logging:
  level: INFO
  file: logs/console.log
```

## CI/CD Pipeline

The project includes a GitHub Actions workflow for automated testing and deployment:

1. **Lint**: Code quality checks (Black, isort, Flake8, MyPy)
2. **Security**: Bandit, Safety, Slither analysis
3. **Test**: Unit and integration tests
4. **Build**: Package build
5. **Deploy**: Automated deployment to testnet/mainnet

## Project Structure

```
quantum_crypto_console/
├── __init__.py
├── __main__.py
├── main.py
├── config/
│   ├── settings.yaml
│   └── ci_cd.yaml
├── core/
│   ├── console.py
│   ├── config_manager.py
│   └── logger.py
├── quantum/
│   ├── quantum_core.py
│   ├── quantum_rng.py
│   ├── quantum_key_distribution.py
│   └── quantum_circuits.py
├── blockchain/
│   ├── web3_core.py
│   ├── wallet_manager.py
│   ├── smart_contracts.py
│   └── transaction_manager.py
├── testing/
│   ├── test_framework.py
│   ├── contract_testing.py
│   └── security_analyzer.py
├── deployment/
│   ├── deployer.py
│   ├── network_manager.py
│   └── verifier.py
├── utils/
│   ├── helpers.py
│   └── notifications.py
├── web/
│   ├── server.py
│   ├── templates/
│   └── static/
├── scripts/
│   └── automate.py
├── contracts/
│   └── templates/
└── logs/
```

## Sample Contracts

The project includes sample contracts:

- **QuantumToken.sol**: ERC-20 token with quantum-resistant features
- **QuantumVault.sol**: Secure vault with quantum-enhanced security

## Dependencies

### Core
- Python 3.11+
- Web3.py - Ethereum interaction
- Qiskit, Cirq, PennyLane - Quantum computing
- pycryptodome - Cryptographic functions

### Development
- pytest - Testing framework
- Black, isort - Code formatting
- MyPy - Type checking
- Bandit - Security analysis

### Optional
- aiohttp - Async HTTP for web dashboard
- aiohttp-cors - CORS support

## Environment Variables

```bash
# RPC URLs
ETHEREUM_RPC_URL=https://eth-mainnet.g.alchemy.com/v2/your-key
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/your-key
POLYGON_RPC_URL=https://polygon-mainnet.g.alchemy.com/v2/your-key

# API Keys
ETHERSCAN_API_KEY=your-api-key
POLYGONSCAN_API_KEY=your-api-key

# Private Keys (for deployment)
DEPLOYER_PRIVATE_KEY=your-private-key

# Notifications (optional)
SLACK_WEBHOOK_URL=https://hooks.slack.com/...
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
TELEGRAM_BOT_TOKEN=your-bot-token
TELEGRAM_CHAT_ID=your-chat-id
```

## License

MIT License - See LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests: `pytest tests/`
5. Submit a pull request

## Security

For security concerns, please email security@example.com

---

Built with ❤️ by the Quantum Crypto Team