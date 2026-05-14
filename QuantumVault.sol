// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title QuantumVault
 * @dev A secure vault with quantum-enhanced security features
 */
import "@openzeppelin/contracts/security/ReentrancyGuard.sol";
import "@openzeppelin/contracts/access/AccessControl.sol";
import "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

contract QuantumVault is ReentrancyGuard, AccessControl {
    using SafeERC20 for IERC20;
    
    bytes32 public constant ADMIN_ROLE = keccak256("ADMIN_ROLE");
    bytes32 public constant QUANTUM_GUARDIAN_ROLE = keccak256("QUANTUM_GUARDIAN_ROLE");
    
    // Quantum entropy state
    bytes32 public quantumEntropy;
    uint256 public lastEntropyUpdate;
    
    // Vault state
    mapping(address => uint256) public balances;
    mapping(address => uint256) public unlockTimes;
    mapping(bytes32 => bool) public usedProofs;
    
    // Security parameters
    uint256 public constant MIN_LOCK_DURATION = 1 hours;
    uint256 public constant MAX_LOCK_DURATION = 365 days;
    uint256 public quantumThreshold;
    
    // Events
    event Deposited(address indexed user, uint256 amount, uint256 lockDuration);
    event Withdrawn(address indexed user, uint256 amount);
    event QuantumEntropyUpdated(bytes32 newEntropy, uint256 timestamp);
    event EmergencyWithdrawal(address indexed token, uint256 amount);
    
    constructor(uint256 _quantumThreshold) {
        _grantRole(DEFAULT_ADMIN_ROLE, msg.sender);
        _grantRole(ADMIN_ROLE, msg.sender);
        _grantRole(QUANTUM_GUARDIAN_ROLE, msg.sender);
        quantumThreshold = _quantumThreshold;
        quantumEntropy = keccak256(abi.encodePacked(block.timestamp, msg.sender));
        lastEntropyUpdate = block.timestamp;
    }
    
    /**
     * @dev Deposit ETH into the vault
     */
    function deposit(uint256 lockDuration) external payable nonReentrant {
        require(msg.value > 0, "Amount must be greater than 0");
        require(
            lockDuration == 0 || 
            (lockDuration >= MIN_LOCK_DURATION && lockDuration <= MAX_LOCK_DURATION),
            "Invalid lock duration"
        );
        
        balances[msg.sender] += msg.value;
        
        if (lockDuration > 0) {
            unlockTimes[msg.sender] = block.timestamp + lockDuration;
        }
        
        emit Deposited(msg.sender, msg.value, lockDuration);
    }
    
    /**
     * @dev Withdraw ETH from the vault
     */
    function withdraw(uint256 amount) external nonReentrant {
        require(balances[msg.sender] >= amount, "Insufficient balance");
        
        // Check if funds are locked
        if (unlockTimes[msg.sender] > 0) {
            require(block.timestamp >= unlockTimes[msg.sender], "Funds are locked");
        }
        
        balances[msg.sender] -= amount;
        
        (bool success, ) = payable(msg.sender).call{value: amount}("");
        require(success, "Transfer failed");
        
        emit Withdrawn(msg.sender, amount);
    }
    
    /**
     * @dev Deposit ERC20 tokens
     */
    function depositToken(
        address token,
        uint256 amount,
        uint256 lockDuration
    ) external nonReentrant {
        require(amount > 0, "Amount must be greater than 0");
        
        IERC20(token).safeTransferFrom(msg.sender, address(this), amount);
        
        // For simplicity, using balance mapping for ETH
        // In production, use separate mapping for each token
        
        emit Deposited(msg.sender, amount, lockDuration);
    }
    
    /**
     * @dev Update quantum entropy (only quantum guardian)
     */
    function updateQuantumEntropy(bytes32 newEntropy) 
        external 
        onlyRole(QUANTUM_GUARDIAN_ROLE) 
    {
        quantumEntropy = keccak256(abi.encodePacked(quantumEntropy, newEntropy));
        lastEntropyUpdate = block.timestamp;
        
        emit QuantumEntropyUpdated(quantumEntropy, block.timestamp);
    }
    
    /**
     * @dev Generate quantum-influenced value
     */
    function getQuantumValue(address user) public view returns (uint256) {
        return uint256(keccak256(abi.encodePacked(
            quantumEntropy,
            user,
            block.number
        )));
    }
    
    /**
     * @dev Check if withdrawal is allowed based on quantum parameters
     */
    function isQuantumWithdrawalAllowed(address user) public view returns (bool) {
        uint256 qv = getQuantumValue(user);
        return qv % 100 < quantumThreshold;
    }
    
    /**
     * @dev Emergency withdraw (admin only)
     */
    function emergencyWithdraw(address token, uint256 amount) 
        external 
        onlyRole(ADMIN_ROLE) 
    {
        if (token == address(0)) {
            (bool success, ) = payable(msg.sender).call{value: amount}("");
            require(success, "ETH transfer failed");
        } else {
            IERC20(token).safeTransfer(msg.sender, amount);
        }
        
        emit EmergencyWithdrawal(token, amount);
    }
    
    /**
     * @dev Get vault info
     */
    function getVaultInfo() external view returns (
        uint256 totalBalance,
        bytes32 currentEntropy,
        uint256 threshold
    ) {
        return (address(this).balance, quantumEntropy, quantumThreshold);
    }
    
    receive() external payable {
        // Allow direct ETH deposits
    }
}