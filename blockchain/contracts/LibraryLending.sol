// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

/**
 * @title LibraryLending
 * @dev Smart contract for managing library book lending on Ethereum blockchain
 */
contract LibraryLending {
    
    // Transaction types
    enum TransactionType { Borrow, Return, Renew, Fine }
    
    // Transaction structure
    struct Transaction {
        TransactionType transactionType;
        string userId;
        string bookId;
        string libraryId;
        uint256 timestamp;
        uint256 dueDate;
        uint256 fineAmount;
        uint256 blockNumber;
    }
    
    // Book borrowing information
    struct BookBorrowing {
        string userId;
        string libraryId;
        uint256 borrowTimestamp;
        uint256 dueDate;
        uint256 renewalCount;
        bool isActive;
    }
    
    // Contract owner
    address public owner;
    
    // Contract configuration
    uint256 public maxBorrowDays;
    uint256 public maxRenewals;
    uint256 public finePerDay; // in wei (1 ETH = 10^18 wei)
    uint256 public maxBooksPerUser;
    
    // Storage
    mapping(string => BookBorrowing) public activeBorrowings; // bookId => BookBorrowing
    mapping(string => Transaction[]) public bookHistory; // bookId => Transaction[]
    mapping(string => uint256) public userBorrowCount; // userId => count of active borrowings
    Transaction[] public allTransactions;
    
    // Events
    event BookBorrowed(
        string indexed userId,
        string indexed bookId,
        string libraryId,
        uint256 dueDate,
        uint256 timestamp
    );
    
    event BookReturned(
        string indexed userId,
        string indexed bookId,
        string libraryId,
        uint256 fineAmount,
        uint256 timestamp
    );
    
    event BookRenewed(
        string indexed userId,
        string indexed bookId,
        string libraryId,
        uint256 newDueDate,
        uint256 timestamp
    );
    
    event FineApplied(
        string indexed userId,
        string indexed bookId,
        uint256 fineAmount,
        uint256 timestamp
    );
    
    // Modifiers
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this function");
        _;
    }
    
    // Constructor
    constructor(
        uint256 _maxBorrowDays,
        uint256 _maxRenewals,
        uint256 _finePerDay,
        uint256 _maxBooksPerUser
    ) {
        owner = msg.sender;
        maxBorrowDays = _maxBorrowDays;
        maxRenewals = _maxRenewals;
        finePerDay = _finePerDay;
        maxBooksPerUser = _maxBooksPerUser;
    }
    
    /**
     * @dev Borrow a book
     * @param userId User ID
     * @param bookId Book ID
     * @param libraryId Library ID
     */
    function borrowBook(
        string memory userId,
        string memory bookId,
        string memory libraryId
    ) public {
        // Check if user has reached borrowing limit
        require(
            userBorrowCount[userId] < maxBooksPerUser,
            "User has reached maximum borrowing limit"
        );
        
        // Check if book is available
        require(
            !activeBorrowings[bookId].isActive,
            "Book is currently borrowed"
        );
        
        uint256 timestamp = block.timestamp;
        uint256 dueDate = timestamp + (maxBorrowDays * 1 days);
        
        // Create borrowing record
        activeBorrowings[bookId] = BookBorrowing({
            userId: userId,
            libraryId: libraryId,
            borrowTimestamp: timestamp,
            dueDate: dueDate,
            renewalCount: 0,
            isActive: true
        });
        
        // Update user borrow count
        userBorrowCount[userId]++;
        
        // Create transaction
        Transaction memory tx = Transaction({
            transactionType: TransactionType.Borrow,
            userId: userId,
            bookId: bookId,
            libraryId: libraryId,
            timestamp: timestamp,
            dueDate: dueDate,
            fineAmount: 0,
            blockNumber: block.number
        });
        
        bookHistory[bookId].push(tx);
        allTransactions.push(tx);
        
        emit BookBorrowed(userId, bookId, libraryId, dueDate, timestamp);
    }
    
    /**
     * @dev Return a book
     * @param userId User ID
     * @param bookId Book ID
     * @param libraryId Library ID where book is being returned
     */
    function returnBook(
        string memory userId,
        string memory bookId,
        string memory libraryId
    ) public {
        BookBorrowing storage borrowing = activeBorrowings[bookId];
        
        // Check if book is borrowed
        require(borrowing.isActive, "Book is not currently borrowed");
        
        // Check if user owns this borrowing
        require(
            keccak256(bytes(borrowing.userId)) == keccak256(bytes(userId)),
            "Book is not borrowed by this user"
        );
        
        uint256 timestamp = block.timestamp;
        uint256 fineAmount = 0;
        
        // Calculate fine if overdue (only if returning to same library)
        if (timestamp > borrowing.dueDate) {
            if (keccak256(bytes(borrowing.libraryId)) == keccak256(bytes(libraryId))) {
                uint256 daysOverdue = (timestamp - borrowing.dueDate) / 1 days;
                fineAmount = daysOverdue * finePerDay;
                
                if (fineAmount > 0) {
                    // Create fine transaction
                    Transaction memory fineTx = Transaction({
                        transactionType: TransactionType.Fine,
                        userId: userId,
                        bookId: bookId,
                        libraryId: libraryId,
                        timestamp: timestamp,
                        dueDate: 0,
                        fineAmount: fineAmount,
                        blockNumber: block.number
                    });
                    
                    bookHistory[bookId].push(fineTx);
                    allTransactions.push(fineTx);
                    
                    emit FineApplied(userId, bookId, fineAmount, timestamp);
                }
            }
        }
        
        // Create return transaction
        Transaction memory tx = Transaction({
            transactionType: TransactionType.Return,
            userId: userId,
            bookId: bookId,
            libraryId: libraryId,
            timestamp: timestamp,
            dueDate: 0,
            fineAmount: fineAmount,
            blockNumber: block.number
        });
        
        bookHistory[bookId].push(tx);
        allTransactions.push(tx);
        
        // Update user borrow count
        userBorrowCount[userId]--;
        
        // Clear borrowing record
        borrowing.isActive = false;
        
        emit BookReturned(userId, bookId, libraryId, fineAmount, timestamp);
    }
    
    /**
     * @dev Renew a book
     * @param userId User ID
     * @param bookId Book ID
     * @param libraryId Library ID
     */
    function renewBook(
        string memory userId,
        string memory bookId,
        string memory libraryId
    ) public {
        BookBorrowing storage borrowing = activeBorrowings[bookId];
        
        // Check if book is borrowed
        require(borrowing.isActive, "Book is not currently borrowed");
        
        // Check if user owns this borrowing
        require(
            keccak256(bytes(borrowing.userId)) == keccak256(bytes(userId)),
            "Book is not borrowed by this user"
        );
        
        // Check renewal limit
        require(
            borrowing.renewalCount < maxRenewals,
            "Maximum renewals already used"
        );
        
        uint256 timestamp = block.timestamp;
        uint256 newDueDate = timestamp + (maxBorrowDays * 1 days);
        
        // Update borrowing record
        borrowing.dueDate = newDueDate;
        borrowing.renewalCount++;
        
        // Create renewal transaction
        Transaction memory tx = Transaction({
            transactionType: TransactionType.Renew,
            userId: userId,
            bookId: bookId,
            libraryId: libraryId,
            timestamp: timestamp,
            dueDate: newDueDate,
            fineAmount: 0,
            blockNumber: block.number
        });
        
        bookHistory[bookId].push(tx);
        allTransactions.push(tx);
        
        emit BookRenewed(userId, bookId, libraryId, newDueDate, timestamp);
    }
    
    /**
     * @dev Get book borrowing information
     * @param bookId Book ID
     * @return BookBorrowing struct
     */
    function getBookBorrowing(string memory bookId) public view returns (BookBorrowing memory) {
        return activeBorrowings[bookId];
    }
    
    /**
     * @dev Get book transaction history
     * @param bookId Book ID
     * @return Array of transactions
     */
    function getBookHistory(string memory bookId) public view returns (Transaction[] memory) {
        return bookHistory[bookId];
    }
    
    /**
     * @dev Get user's active borrowings count
     * @param userId User ID
     * @return Count of active borrowings
     */
    function getUserBorrowCount(string memory userId) public view returns (uint256) {
        return userBorrowCount[userId];
    }
    
    /**
     * @dev Get total number of transactions
     * @return Total transaction count
     */
    function getTotalTransactions() public view returns (uint256) {
        return allTransactions.length;
    }
    
    /**
     * @dev Get transaction by index
     * @param index Transaction index
     * @return Transaction struct
     */
    function getTransaction(uint256 index) public view returns (Transaction memory) {
        require(index < allTransactions.length, "Transaction index out of bounds");
        return allTransactions[index];
    }
    
    /**
     * @dev Update contract configuration (only owner)
     */
    function updateConfiguration(
        uint256 _maxBorrowDays,
        uint256 _maxRenewals,
        uint256 _finePerDay,
        uint256 _maxBooksPerUser
    ) public onlyOwner {
        maxBorrowDays = _maxBorrowDays;
        maxRenewals = _maxRenewals;
        finePerDay = _finePerDay;
        maxBooksPerUser = _maxBooksPerUser;
    }
}



