/**
 * Quantum Cryptocurrency Console - Dashboard JavaScript
 */

// State management
const state = {
    quantumOps: 0,
    deployments: 0,
    testsPassed: 0,
    totalTests: 0,
    securityScore: 100,
    wallet: null,
    activityLog: [],
    network: 'ethereum'
};

// API endpoints
const API = {
    quantum: {
        rng: '/api/quantum/rng',
        qkd: '/api/quantum/qkd',
        grover: '/api/quantum/grover',
        hash: '/api/quantum/hash'
    },
    blockchain: {
        info: '/api/blockchain/info',
        balance: '/api/blockchain/balance',
        deploy: '/api/blockchain/deploy',
        verify: '/api/blockchain/verify'
    },
    wallet: {
        create: '/api/wallet/create',
        import: '/api/wallet/import',
        info: '/api/wallet/info'
    },
    console: {
        execute: '/api/console/execute'
    }
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    updateTime();
    setInterval(updateTime, 1000);
    refreshBlockchain();
    loadActivityLog();
});

// Time update
function updateTime() {
    const now = new Date();
    document.getElementById('current-time').textContent = now.toLocaleTimeString();
}

// Terminal functions
function handleTerminalInput(event) {
    if (event.key === 'Enter') {
        const input = document.getElementById('terminal-input');
        const command = input.value.trim();
        if (command) {
            appendToTerminal(`qcrypto> ${command}`, 'text-white');
            executeCommand(command);
            input.value = '';
        }
    }
}

function appendToTerminal(message, className = 'text-gray-300') {
    const output = document.getElementById('terminal-output');
    const line = document.createElement('div');
    line.className = className;
    line.textContent = message;
    output.appendChild(line);
    output.scrollTop = output.scrollHeight;
}

function clearTerminal() {
    const output = document.getElementById('terminal-output');
    output.innerHTML = `
        <div class="text-green-400 mb-2">Quantum Crypto Console v1.0.0</div>
        <div class="text-gray-500 mb-4">Type 'help' for available commands</div>
    `;
}

async function executeCommand(command) {
    try {
        const response = await fetch(API.console.execute, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ command })
        });
        
        const data = await response.json();
        
        if (data.success) {
            if (Array.isArray(data.output)) {
                data.output.forEach(line => appendToTerminal(line));
            } else {
                appendToTerminal(data.output);
            }
        } else {
            appendToTerminal(`Error: ${data.error}`, 'text-red-400');
        }
    } catch (error) {
        appendToTerminal(`Error: ${error.message}`, 'text-red-400');
    }
}

// Quantum functions
async function runQuantumRNG() {
    const bits = 256;
    appendToTerminal(`Generating ${bits} random bits using quantum RNG...`, 'text-indigo-400');
    
    try {
        const response = await fetch(API.quantum.rng, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ bits })
        });
        
        const data = await response.json();
        
        if (data.success) {
            appendToTerminal(`Random bytes: ${data.random_hex}`, 'text-green-400');
            addActivity('Quantum RNG', `Generated ${bits} random bits`);
            state.quantumOps++;
            updateStats();
        } else {
            appendToTerminal(`Error: ${data.error}`, 'text-red-400');
        }
    } catch (error) {
        appendToTerminal(`Error: ${error.message}`, 'text-red-400');
    }
}

async function runQKD() {
    const protocol = 'bb84';
    const keyLength = 256;
    appendToTerminal(`Simulating ${protocol.toUpperCase()} protocol...`, 'text-purple-400');
    
    try {
        const response = await fetch(API.quantum.qkd, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ protocol, key_length: keyLength })
        });
        
        const data = await response.json();
        
        if (data.success) {
            appendToTerminal(`QBER: ${data.qber.toFixed(4)}`, 'text-green-400');
            appendToTerminal(`Key length: ${data.key_length}`, 'text-green-400');
            appendToTerminal(`Secure: ${data.secure ? 'Yes' : 'No'}`, data.secure ? 'text-green-400' : 'text-yellow-400');
            addActivity('QKD', `${protocol.toUpperCase()} - ${data.key_length} bit key`);
            state.quantumOps++;
            updateStats();
        } else {
            appendToTerminal(`Error: ${data.error}`, 'text-red-400');
        }
    } catch (error) {
        appendToTerminal(`Error: ${error.message}`, 'text-red-400');
    }
}

async function runGrover() {
    const qubits = 4;
    appendToTerminal(`Running Grover's search with ${qubits} qubits...`, 'text-pink-400');
    
    try {
        const response = await fetch(API.quantum.grover, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ qubits })
        });
        
        const data = await response.json();
        
        if (data.success) {
            appendToTerminal(`Circuit depth: ${data.depth}`, 'text-green-400');
            appendToTerminal(`Gate count: ${data.gates}`, 'text-green-400');
            addActivity('Grover Search', `${qubits} qubits - ${data.gates} gates`);
            state.quantumOps++;
            updateStats();
        } else {
            appendToTerminal(`Error: ${data.error}`, 'text-red-400');
        }
    } catch (error) {
        appendToTerminal(`Error: ${error.message}`, 'text-red-400');
    }
}

async function runHashCircuit() {
    const qubits = 8;
    appendToTerminal(`Creating quantum hash circuit...`, 'text-blue-400');
    
    try {
        const response = await fetch(API.quantum.hash, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ qubits })
        });
        
        const data = await response.json();
        
        if (data.success) {
            appendToTerminal(`Hash output: ${data.hash}`, 'text-green-400');
            addActivity('Quantum Hash', `${qubits} qubit hash`);
            state.quantumOps++;
            updateStats();
        } else {
            appendToTerminal(`Error: ${data.error}`, 'text-red-400');
        }
    } catch (error) {
        appendToTerminal(`Error: ${error.message}`, 'text-red-400');
    }
}

// Blockchain functions
async function refreshBlockchain() {
    const network = document.getElementById('network-select').value;
    
    try {
        const response = await fetch(`${API.blockchain.info}?network=${network}`);
        const data = await response.json();
        
        if (data.success) {
            document.getElementById('block-number').textContent = data.block_number.toLocaleString();
            document.getElementById('gas-price').textContent = `${(data.gas_price / 1e9).toFixed(2)} Gwei`;
            document.getElementById('chain-id').textContent = data.chain_id;
            document.getElementById('network-status').textContent = `Connected: ${network.charAt(0).toUpperCase() + network.slice(1)}`;
        }
    } catch (error) {
        document.getElementById('block-number').textContent = 'Error';
        document.getElementById('gas-price').textContent = 'Error';
        document.getElementById('chain-id').textContent = 'Error';
    }
}

// Wallet functions
async function createWallet() {
    try {
        const response = await fetch(API.wallet.create, { method: 'POST' });
        const data = await response.json();
        
        if (data.success) {
            state.wallet = data.wallet;
            document.getElementById('wallet-address').textContent = data.wallet.address;
            document.getElementById('wallet-balance').textContent = '0.0000 ETH';
            appendToTerminal(`New wallet created: ${data.wallet.address}`, 'text-yellow-400');
            appendToTerminal('⚠️ Save your private key securely!', 'text-red-400');
            addActivity('Wallet', 'New wallet created');
        } else {
            appendToTerminal(`Error: ${data.error}`, 'text-red-400');
        }
    } catch (error) {
        appendToTerminal(`Error: ${error.message}`, 'text-red-400');
    }
}

// Deployment functions
function showDeployModal() {
    document.getElementById('deploy-modal').classList.remove('hidden');
    document.getElementById('deploy-modal').classList.add('flex');
}

function hideDeployModal() {
    document.getElementById('deploy-modal').classList.add('hidden');
    document.getElementById('deploy-modal').classList.remove('flex');
}

async function deployContract() {
    const contractName = document.getElementById('deploy-contract-name').value;
    const args = document.getElementById('deploy-args').value.split(',').map(a => a.trim()).filter(a => a);
    const network = document.getElementById('network-select').value;
    
    if (!contractName) {
        appendToTerminal('Error: Contract name required', 'text-red-400');
        return;
    }
    
    appendToTerminal(`Deploying ${contractName} to ${network}...`, 'text-blue-400');
    hideDeployModal();
    
    try {
        const response = await fetch(API.blockchain.deploy, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ contract_name: contractName, args, network })
        });
        
        const data = await response.json();
        
        if (data.success) {
            appendToTerminal(`Deployed at: ${data.address}`, 'text-green-400');
            appendToTerminal(`Tx Hash: ${data.tx_hash}`, 'text-gray-400');
            state.deployments++;
            addActivity('Deploy', `${contractName} -> ${data.address}`);
            updateStats();
        } else {
            appendToTerminal(`Error: ${data.error}`, 'text-red-400');
        }
    } catch (error) {
        appendToTerminal(`Error: ${error.message}`, 'text-red-400');
    }
}

function showVerifyModal() {
    appendToTerminal('Verify modal - coming soon', 'text-yellow-400');
}

function showImportModal() {
    appendToTerminal('Import modal - coming soon', 'text-yellow-400');
}

// Activity log
function addActivity(type, message) {
    const now = new Date();
    const entry = {
        time: now.toLocaleTimeString(),
        type,
        message
    };
    state.activityLog.unshift(entry);
    if (state.activityLog.length > 50) state.activityLog.pop();
    renderActivityLog();
}

function loadActivityLog() {
    renderActivityLog();
}

function renderActivityLog() {
    const container = document.getElementById('activity-log');
    
    if (state.activityLog.length === 0) {
        container.innerHTML = '<div class="text-center text-gray-500 py-4">No recent activity</div>';
        return;
    }
    
    container.innerHTML = state.activityLog.slice(0, 10).map(entry => `
        <div class="flex items-start space-x-3 py-2 border-b border-white/5">
            <span class="text-xs text-gray-500">${entry.time}</span>
            <div>
                <span class="text-xs font-semibold text-indigo-400">${entry.type}</span>
                <p class="text-sm text-gray-300">${entry.message}</p>
            </div>
        </div>
    `).join('');
}

// Stats update
function updateStats() {
    document.getElementById('stat-quantum').textContent = state.quantumOps;
    document.getElementById('stat-deployments').textContent = state.deployments;
    
    if (state.totalTests > 0) {
        const passRate = (state.testsPassed / state.totalTests * 100).toFixed(0);
        document.getElementById('stat-tests').textContent = `${passRate}%`;
    }
    
    document.getElementById('stat-security').textContent = state.securityScore;
}

// Utility functions
function formatAddress(address) {
    if (!address) return 'N/A';
    return `${address.slice(0, 6)}...${address.slice(-4)}`;
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}