// API Configuration - dynamically detect port from current URL
function getApiBaseUrl() {
    // Get the current window location
    const protocol = window.location.protocol; // http: or https:
    const hostname = window.location.hostname; // localhost or IP address
    let port = window.location.port; // Get port from URL
    
    // If no port is specified, use default ports
    if (!port || port === '') {
        port = protocol === 'https:' ? '443' : '80';
    }
    
    // Construct API base URL using the same host and port as the current page
    // For default ports (80/443), don't include port in URL
    if ((protocol === 'http:' && port === '80') || (protocol === 'https:' && port === '443')) {
        return `${protocol}//${hostname}`;
    }
    return `${protocol}//${hostname}:${port}`;
}

// Set API_BASE_URL dynamically - will work on any port
const API_BASE_URL = getApiBaseUrl();

// Log for debugging (can be removed in production)
console.log('API Base URL:', API_BASE_URL);

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Check authentication first
    checkAuthAndRedirect();
    
    checkAPIStatus();
    // Dashboard and users will be loaded after auth check
    
    // Set up navigation click handlers
    document.querySelectorAll('[data-section]').forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            const sectionId = this.getAttribute('data-section');
            showSection(sectionId, e);
        });
    });
});

// Check authentication and redirect if needed
async function checkAuthAndRedirect() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/auth/status`, {
            credentials: 'include'
        });
        const data = await response.json();
        
        if (!data.logged_in) {
            // Not logged in, redirect to login
            window.location.href = '/login';
            return;
        }
        
        // Store session info
        sessionStorage.setItem('logged_in', 'true');
        sessionStorage.setItem('username', data.username || '');
        sessionStorage.setItem('role', data.role || 'user');
        sessionStorage.setItem('user_id', data.user_id || '');
        
        // Show/hide role-based navigation items
        const adminOnlyItems = document.querySelectorAll('.admin-only');
        const userOnlyItems = document.querySelectorAll('.user-only');
        
        if (data.role === 'admin') {
            adminOnlyItems.forEach(item => {
                item.style.display = 'block';
            });
            userOnlyItems.forEach(item => {
                item.style.display = 'none';
            });
        } else {
            adminOnlyItems.forEach(item => {
                item.style.display = 'none';
            });
            userOnlyItems.forEach(item => {
                item.style.display = 'block';
            });
        }
        
        // Show user info in navbar
        updateNavbarWithUser(data);
        
        // Load role-specific dashboard
        if (data.role === 'admin') {
            loadAdminDashboard();
        } else {
            loadUserDashboard();
        }
    } catch (error) {
        console.error('Error checking auth:', error);
        // If error, redirect to login
        window.location.href = '/login';
    }
}

// Update navbar with user info
function updateNavbarWithUser(authData) {
    const navbar = document.querySelector('.navbar');
    if (navbar && authData.username) {
        const userInfo = navbar.querySelector('.user-info') || document.createElement('span');
        userInfo.className = 'text-white user-info';
        userInfo.innerHTML = `
            <i class="fas fa-user"></i> ${authData.username} 
            <span class="badge bg-${authData.role === 'admin' ? 'danger' : 'primary'}">${authData.role}</span>
            <button class="btn btn-sm btn-outline-light ms-2" onclick="logout()">
                <i class="fas fa-sign-out-alt"></i> Logout
            </button>
        `;
        if (!navbar.querySelector('.user-info')) {
            navbar.querySelector('.container-fluid').appendChild(userInfo);
        }
    }
}

// Logout function
async function logout() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/auth/logout`, {
            method: 'POST',
            credentials: 'include'
        });
        
        sessionStorage.clear();
        window.location.href = '/login';
    } catch (error) {
        console.error('Logout error:', error);
        sessionStorage.clear();
        window.location.href = '/login';
    }
}

// Show section
function showSection(sectionId, event) {
    // Prevent default link behavior
    if (event) {
        event.preventDefault();
        event.stopPropagation();
    }
    
    console.log('Switching to section:', sectionId);
    
    // Hide all sections
    document.querySelectorAll('.content-section').forEach(section => {
        section.style.display = 'none';
    });
    
    // Remove active class from all nav items
    document.querySelectorAll('.list-group-item').forEach(item => {
        item.classList.remove('active');
    });
    
    // Show selected section
    const targetSection = document.getElementById(sectionId);
    if (!targetSection) {
        console.error('Section not found:', sectionId);
        return;
    }
    
    targetSection.style.display = 'block';
    console.log('Section displayed:', sectionId);
    
    // Add active class to clicked nav item
    if (event && event.currentTarget) {
        event.currentTarget.classList.add('active');
    } else {
        // Fallback: find nav item by data-section attribute
        document.querySelectorAll('[data-section]').forEach(item => {
            if (item.getAttribute('data-section') === sectionId) {
                item.classList.add('active');
            }
        });
    }
    
    // Load section-specific data
    if (sectionId === 'dashboard') {
        const role = sessionStorage.getItem('role');
        if (role === 'admin') {
            loadAdminDashboard();
        } else {
            loadUserDashboard();
        }
    } else if (sectionId === 'users') {
        // Only admins can see users list
        const role = sessionStorage.getItem('role');
        if (role === 'admin') {
            loadUsers();
        } else {
            showToast('Access denied. Admin only.', 'error');
            showSection('dashboard', event);
        }
    } else if (sectionId === 'books') {
        // Only admins can see books management
        const role = sessionStorage.getItem('role');
        if (role === 'admin') {
            loadBooksManagement();
        } else {
            showToast('Access denied. Admin only.', 'error');
            showSection('dashboard', event);
        }
    } else if (sectionId === 'fines') {
        // Only admins can see fines management
        const role = sessionStorage.getItem('role');
        if (role === 'admin') {
            loadFinesManagement();
        } else {
            showToast('Access denied. Admin only.', 'error');
            showSection('dashboard', event);
        }
    } else if (sectionId === 'blockchain') {
        // Only admins can see blockchain
        const role = sessionStorage.getItem('role');
        if (role === 'admin') {
            loadBlockchainStats();
        } else {
            showToast('Access denied. Admin only.', 'error');
            showSection('dashboard', event);
        }
    } else if (sectionId === 'admin') {
        loadAdminPanel();
    } else if (sectionId === 'available-books') {
        loadAvailableBooks();
    }
}

// Check API Status
async function checkAPIStatus() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/health`);
        const data = await response.json();
        
        const statusDiv = document.getElementById('apiStatus');
        if (response.ok) {
            statusDiv.innerHTML = '<span class="badge bg-success">Online</span>';
        } else {
            statusDiv.innerHTML = '<span class="badge bg-danger">Offline</span>';
        }
    } catch (error) {
        document.getElementById('apiStatus').innerHTML = '<span class="badge bg-danger">Offline</span>';
    }
}

// Load Admin Dashboard
async function loadAdminDashboard() {
    try {
        document.getElementById('adminDashboard').style.display = 'block';
        document.getElementById('userDashboard').style.display = 'none';
        
        // Load users count
        const usersResponse = await fetch(`${API_BASE_URL}/api/users`);
        if (usersResponse.ok) {
            const usersData = await usersResponse.json();
            document.getElementById('totalUsers').textContent = usersData.count || 0;
        }
        
        // Load blockchain stats
        const statsResponse = await fetch(`${API_BASE_URL}/api/admin/stats?node_id=node1`);
        if (statsResponse.ok) {
            const statsData = await statsResponse.json();
            document.getElementById('blockchainLength').textContent = statsData.chain_length || 0;
            
            // Calculate active borrowings (simplified)
            const activeBorrowings = statsData.transaction_types?.borrow || 0;
            document.getElementById('activeBorrowings').textContent = activeBorrowings;
        }
        
        // Load recent activity
        loadRecentActivity();
    } catch (error) {
        console.error('Error loading admin dashboard:', error);
    }
}

// Load User Dashboard
async function loadUserDashboard() {
    try {
        document.getElementById('adminDashboard').style.display = 'none';
        document.getElementById('userDashboard').style.display = 'block';
        
        const userId = sessionStorage.getItem('user_id');
        if (!userId) {
            document.getElementById('userBorrowedBooksList').innerHTML = 
                '<p class="text-danger">User ID not found. Please log in again.</p>';
            return;
        }
        
        // Load user status
        const statusResponse = await fetch(`${API_BASE_URL}/api/user/status/${userId}?node_id=node1`);
        if (statusResponse.ok) {
            const statusData = await statusResponse.json();
            
            // Update stats
            const borrowedCount = statusData.active_borrowings?.length || 0;
            document.getElementById('userBorrowedBooks').textContent = borrowedCount;
            
            const totalFines = statusData.total_fines || 0;
            document.getElementById('userFines').textContent = `$${totalFines.toFixed(2)}`;
            
            const userStatus = statusData.status || 'active';
            document.getElementById('userStatus').textContent = userStatus.charAt(0).toUpperCase() + userStatus.slice(1);
            
            // Show borrowed books
            const borrowedListDiv = document.getElementById('userBorrowedBooksList');
            if (statusData.active_borrowings && statusData.active_borrowings.length > 0) {
                let html = '<div class="table-responsive"><table class="table table-striped">';
                html += '<thead><tr><th>Book ID</th><th>Library</th><th>Borrowed Date</th><th>Due Date</th><th>Status</th></tr></thead><tbody>';
                
                statusData.active_borrowings.forEach(borrowing => {
                    const borrowTimestamp = borrowing.borrow_date || borrowing.borrow_timestamp || 0;
                    const dueTimestamp = borrowing.due_date || 0;
                    
                    let borrowDateStr = 'N/A';
                    let dueDateStr = 'N/A';
                    let isOverdue = false;
                    
                    if (borrowTimestamp > 0) {
                        borrowDateStr = new Date(borrowTimestamp * 1000).toLocaleDateString();
                    }
                    
                    if (dueTimestamp > 0) {
                        const dueDate = new Date(dueTimestamp * 1000);
                        const now = new Date();
                        isOverdue = dueDate < now;
                        dueDateStr = dueDate.toLocaleDateString();
                    }
                    
                    html += `<tr>`;
                    html += `<td>${borrowing.book_id || 'N/A'}</td>`;
                    html += `<td>${borrowing.library_id || 'N/A'}</td>`;
                    html += `<td>${borrowDateStr}</td>`;
                    html += `<td>${dueDateStr} ${isOverdue ? '<span class="badge bg-danger">Overdue</span>' : ''}</td>`;
                    html += `<td><span class="badge bg-${isOverdue ? 'danger' : 'success'}">${isOverdue ? 'Overdue' : 'Active'}</span></td>`;
                    html += `</tr>`;
                });
                
                html += '</tbody></table></div>';
                borrowedListDiv.innerHTML = html;
            } else {
                borrowedListDiv.innerHTML = '<p class="text-muted">You have no borrowed books at the moment.</p>';
            }
            
            // Show borrowing history (from blockchain transactions)
            const historyDiv = document.getElementById('userBorrowingHistory');
            const historyData = statusData.transaction_history || statusData.blockchain_active_borrowings || [];
            
            if (historyData && historyData.length > 0) {
                let html = '<div class="table-responsive"><table class="table table-striped table-sm">';
                html += '<thead><tr><th>Book ID</th><th>Type</th><th>Date</th><th>Library</th></tr></thead><tbody>';
                
                historyData.forEach(tx => {
                    const txType = tx.transaction_type || 'Borrow';
                    const timestamp = tx.timestamp || tx.borrow_timestamp || 0;
                    const dateStr = timestamp > 0 ? new Date(timestamp * 1000).toLocaleString() : 'N/A';
                    
                    html += `<tr>`;
                    html += `<td>${tx.book_id || 'N/A'}</td>`;
                    html += `<td><span class="badge bg-primary">${txType}</span></td>`;
                    html += `<td>${dateStr}</td>`;
                    html += `<td>${tx.library_id || 'N/A'}</td>`;
                    html += `</tr>`;
                });
                
                html += '</tbody></table></div>';
                historyDiv.innerHTML = html;
            } else {
                historyDiv.innerHTML = '<p class="text-muted">No borrowing history found.</p>';
            }
        } else {
            document.getElementById('userBorrowedBooksList').innerHTML = 
                '<p class="text-danger">Error loading your borrowing status.</p>';
        }
    } catch (error) {
        console.error('Error loading user dashboard:', error);
        document.getElementById('userBorrowedBooksList').innerHTML = 
            '<p class="text-danger">Error loading dashboard. Please try again.</p>';
    }
}

// Load Dashboard (legacy - for backward compatibility)
async function loadDashboard() {
    const role = sessionStorage.getItem('role');
    if (role === 'admin') {
        await loadAdminDashboard();
    } else {
        await loadUserDashboard();
    }
}

// Load Recent Activity
async function loadRecentActivity() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/admin/stats?node_id=node1`);
        if (response.ok) {
            const data = await response.json();
            const activityDiv = document.getElementById('recentActivity');
            
            let html = '<div class="list-group">';
            html += `<div class="list-group-item"><strong>Total Transactions:</strong> ${data.total_transactions || 0}</div>`;
            if (data.transaction_types) {
                html += `<div class="list-group-item"><strong>Borrows:</strong> ${data.transaction_types.borrow || 0}</div>`;
                html += `<div class="list-group-item"><strong>Returns:</strong> ${data.transaction_types.return || 0}</div>`;
                html += `<div class="list-group-item"><strong>Renewals:</strong> ${data.transaction_types.renew || 0}</div>`;
                html += `<div class="list-group-item"><strong>Fines:</strong> ${data.transaction_types.fine || 0}</div>`;
            }
            html += '</div>';
            activityDiv.innerHTML = html;
        }
    } catch (error) {
        console.error('Error loading activity:', error);
    }
}

// Load Users
async function loadUsers() {
    try {
        console.log('Loading users...');
        const response = await fetch(`${API_BASE_URL}/api/users`);
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        console.log('Users data:', data);
        
        const tbody = document.getElementById('usersTable');
        if (!tbody) {
            console.error('usersTable element not found');
            return;
        }
        
        if (data.success && data.users && data.users.length > 0) {
            tbody.innerHTML = data.users.map(user => `
                <tr>
                    <td>${user.user_id}</td>
                    <td>${user.name || '-'}</td>
                    <td>${user.email || '-'}</td>
                    <td><span class="user-status-badge ${user.status || 'active'}">${user.status || 'active'}</span></td>
                    <td>${user.total_books_borrowed || 0}</td>
                    <td>$${(user.total_fines_paid || 0).toFixed(2)}</td>
                    <td>
                        <button class="btn btn-sm btn-info" onclick="viewUserStatus('${user.user_id}')">
                            <i class="fas fa-eye"></i> View
                        </button>
                    </td>
                </tr>
            `).join('');
        } else {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center">No users found. Click "Register New User" to add users.</td></tr>';
        }
    } catch (error) {
        console.error('Error loading users:', error);
        const tbody = document.getElementById('usersTable');
        if (tbody) {
            tbody.innerHTML = 
                '<tr><td colspan="7" class="text-center text-danger">Error loading users: ' + error.message + '</td></tr>';
        }
    }
}

// Show Register Form
function showRegisterForm() {
    const form = document.getElementById('registerForm');
    if (form) {
        form.style.display = 'block';
        const registerForm = document.getElementById('registerUserForm');
        if (registerForm) {
            registerForm.reset();
            // Clear any validation classes
            registerForm.querySelectorAll('.is-invalid').forEach(el => el.classList.remove('is-invalid'));
        }
    }
}

// Add real-time phone validation (only numbers)
document.addEventListener('DOMContentLoaded', function() {
    const phoneInput = document.querySelector('input[name="phone"]');
    if (phoneInput) {
        phoneInput.addEventListener('input', function(e) {
            // Remove any non-digit characters
            this.value = this.value.replace(/[^0-9]/g, '');
            // Limit to 10 digits
            if (this.value.length > 10) {
                this.value = this.value.substring(0, 10);
            }
            // Add validation class
            if (this.value.length === 10) {
                this.classList.remove('is-invalid');
                this.classList.add('is-valid');
            } else if (this.value.length > 0) {
                this.classList.remove('is-valid');
                this.classList.add('is-invalid');
            } else {
                this.classList.remove('is-valid', 'is-invalid');
            }
        });
    }
    
    // Add real-time email validation
    const emailInput = document.querySelector('input[name="email"]');
    if (emailInput) {
        emailInput.addEventListener('blur', function(e) {
            const email = this.value.trim();
            if (email) {
                const emailPattern = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
                if (emailPattern.test(email)) {
                    this.classList.remove('is-invalid');
                    this.classList.add('is-valid');
                } else {
                    this.classList.remove('is-valid');
                    this.classList.add('is-invalid');
                }
            } else {
                this.classList.remove('is-valid', 'is-invalid');
            }
        });
    }
    
    // Update admin node ID display when input changes
    const adminNodeIdInput = document.getElementById('adminNodeIdInput');
    if (adminNodeIdInput) {
        adminNodeIdInput.addEventListener('change', function(e) {
            const nodeId = this.value || 'node1';
            const nodeIdDisplay = document.getElementById('adminNodeId');
            if (nodeIdDisplay) {
                nodeIdDisplay.textContent = nodeId;
            }
        });
    }
});

// Hide Register Form
function hideRegisterForm() {
    document.getElementById('registerForm').style.display = 'none';
}

// Register User
async function registerUser(event) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const userId = formData.get('user_id');
    const email = formData.get('email');
    const phone = formData.get('phone');
    
    // Validate user_id: must be numeric only
    if (userId) {
        const userIdStr = userId.trim();
        if (!/^[0-9]+$/.test(userIdStr)) {
            showToast('User ID must contain only numbers (no letters or special characters allowed)', 'error');
            return;
        }
    }
    
    // Validate email format
    if (email && email.trim() !== '') {
        const emailPattern = /^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/;
        if (!emailPattern.test(email)) {
            showToast('Invalid email format. Please use format: user@example.com', 'error');
            return;
        }
    }
    
    // Validate phone number (must be exactly 10 digits)
    if (phone && phone.trim() !== '') {
        const phonePattern = /^[0-9]{10}$/;
        if (!phonePattern.test(phone)) {
            showToast('Phone number must be exactly 10 digits', 'error');
            return;
        }
    }
    
    const userData = {
        user_id: formData.get('user_id'),
        name: formData.get('name'),
        email: email ? email.trim() : null,
        phone: phone ? phone.trim() : null,
        notes: formData.get('notes')
    };
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/user/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(userData)
        });
        
        const data = await response.json();
        
        if (response.ok) {
            showToast('User registered successfully!', 'success');
            hideRegisterForm();
            loadUsers();
            loadDashboard();
        } else {
            showToast(data.error || 'Failed to register user', 'error');
        }
    } catch (error) {
        showToast('Error connecting to server', 'error');
    }
}

// View User Status
async function viewUserStatus(userId) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/user/status/${userId}?node_id=node1`);
        const data = await response.json();
        
        if (response.ok) {
            let html = '<div class="modal fade" id="userStatusModal" tabindex="-1">';
            html += '<div class="modal-dialog modal-lg"><div class="modal-content">';
            html += '<div class="modal-header"><h5 class="modal-title">User Status: ' + userId + '</h5>';
            html += '<button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>';
            html += '<div class="modal-body">';
            html += '<p><strong>Name:</strong> ' + (data.name || 'N/A') + '</p>';
            html += '<p><strong>Status:</strong> <span class="badge bg-primary">' + (data.status || 'active') + '</span></p>';
            html += '<p><strong>Total Books Borrowed:</strong> ' + (data.total_books_borrowed || 0) + '</p>';
            html += '<p><strong>Total Fines Paid:</strong> $' + ((data.total_fines_paid || 0).toFixed(2)) + '</p>';
            
            if (data.active_borrowings && data.active_borrowings.length > 0) {
                html += '<h6>Active Borrowings:</h6><ul>';
                data.active_borrowings.forEach(borrowing => {
                    html += '<li>' + borrowing.book_id + ' (Due: ' + new Date(borrowing.due_date * 1000).toLocaleDateString() + ')</li>';
                });
                html += '</ul>';
            }
            
            html += '</div></div></div></div>';
            
            // Remove existing modal
            const existingModal = document.getElementById('userStatusModal');
            if (existingModal) {
                existingModal.remove();
            }
            
            document.body.insertAdjacentHTML('beforeend', html);
            const modal = new bootstrap.Modal(document.getElementById('userStatusModal'));
            modal.show();
        } else {
            showToast(data.error || 'Failed to load user status', 'error');
        }
    } catch (error) {
        showToast('Error loading user status', 'error');
    }
}

// Borrow Book
async function borrowBook(event) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const userId = formData.get('user_id');
    
    // Validate user_id: must be numeric only
    if (userId) {
        const userIdStr = userId.trim();
        if (!/^[0-9]+$/.test(userIdStr)) {
            showToast('User ID must contain only numbers (no letters or special characters allowed)', 'error');
            return;
        }
    }
    
    const borrowData = {
        user_id: userId,
        book_id: formData.get('book_id'),
        library_id: formData.get('library_id'),
        node_id: formData.get('node_id') || 'node1'
    };
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/user/borrow`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(borrowData)
        });
        
        const data = await response.json();
        const resultDiv = document.getElementById('borrowResult');
        
        if (response.ok) {
            // Get borrowing info for display
            const borrowingInfo = data.borrowing_info || {};
            const dueDate = borrowingInfo.due_date || data.due_date || (Date.now() / 1000 + 14 * 24 * 60 * 60); // Default 14 days
            
            resultDiv.innerHTML = `
                <div class="alert alert-success">
                    <h6><i class="fas fa-check-circle"></i> Success</h6>
                    <p>${data.message}</p>
                    <p><strong>Transaction Hash:</strong> ${data.transaction_hash?.substring(0, 20)}...</p>
                    <p><strong>Due Date:</strong> ${new Date(dueDate * 1000).toLocaleDateString()}</p>
                </div>
            `;
            showToast('Book borrowed successfully!', 'success');
            
            // Reload dashboard after a short delay to allow transaction to be processed
            setTimeout(() => {
                loadDashboard().catch(err => {
                    console.error('Error reloading dashboard:', err);
                    // Don't show error toast if dashboard reload fails - transaction was successful
                });
            }, 1000);
        } else {
            resultDiv.innerHTML = `
                <div class="alert alert-danger">
                    <h6><i class="fas fa-exclamation-circle"></i> Error</h6>
                    <p>${data.error || 'Failed to borrow book'}</p>
                </div>
            `;
            showToast(data.error || 'Failed to borrow book', 'error');
        }
    } catch (error) {
        console.error('Borrow error:', error);
        const resultDiv = document.getElementById('borrowResult');
        if (resultDiv) {
            resultDiv.innerHTML = `
                <div class="alert alert-warning">
                    <h6><i class="fas fa-exclamation-triangle"></i> Warning</h6>
                    <p>The transaction may have succeeded, but there was an error processing the response.</p>
                    <p>Please check your dashboard to confirm the book was borrowed.</p>
                    <p class="small text-muted">Error: ${error.message || 'Unknown error'}</p>
                </div>
            `;
        }
        // Don't show error toast - transaction might have succeeded
    }
}

// Return Book
async function returnBook(event) {
    event.preventDefault();
    
    const formData = new FormData(event.target);
    const userId = formData.get('user_id');
    
    // Validate user_id: must be numeric only
    if (userId) {
        const userIdStr = userId.trim();
        if (!/^[0-9]+$/.test(userIdStr)) {
            showToast('User ID must contain only numbers (no letters or special characters allowed)', 'error');
            return;
        }
    }
    
    const returnData = {
        user_id: userId,
        book_id: formData.get('book_id'),
        library_id: formData.get('library_id'),
        node_id: formData.get('node_id') || 'node1'
    };
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/user/return`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(returnData)
        });
        
        const data = await response.json();
        const resultDiv = document.getElementById('returnResult');
        
        if (response.ok) {
            let html = '<div class="alert alert-success">';
            html += '<h6><i class="fas fa-check-circle"></i> Success</h6>';
            html += '<p>' + data.message + '</p>';
            html += '<p><strong>Book ID:</strong> ' + data.transaction.book_id + '</p>';
            
            if (data.fine_applied > 0) {
                html += '<p><strong>Fine Applied:</strong> $' + data.fine_applied.toFixed(2) + '</p>';
            } else {
                html += '<p><strong>Fine Applied:</strong> $0.00</p>';
            }
            
            html += '<p><strong>Borrowed from:</strong> ' + (data.borrow_library || 'N/A') + '</p>';
            html += '<p><strong>Returned to:</strong> ' + (data.return_library || 'N/A') + '</p>';
            html += '<p><strong>Transaction Hash:</strong> ' + (data.transaction_hash?.substring(0, 20) || 'N/A') + '...</p>';
            html += '</div>';
            
            resultDiv.innerHTML = html;
            showToast('Book returned successfully!', 'success');
            
            // Reload dashboard after a short delay to allow transaction to be processed
            setTimeout(() => {
                loadDashboard().catch(err => {
                    console.error('Error reloading dashboard:', err);
                    // Don't show error toast if dashboard reload fails - transaction was successful
                });
            }, 1000);
        } else {
            resultDiv.innerHTML = `
                <div class="alert alert-danger">
                    <h6><i class="fas fa-exclamation-circle"></i> Error</h6>
                    <p>${data.error || 'Failed to return book'}</p>
                </div>
            `;
            showToast(data.error || 'Failed to return book', 'error');
        }
    } catch (error) {
        console.error('Return error:', error);
        const resultDiv = document.getElementById('returnResult');
        if (resultDiv) {
            resultDiv.innerHTML = `
                <div class="alert alert-warning">
                    <h6><i class="fas fa-exclamation-triangle"></i> Warning</h6>
                    <p>The transaction may have succeeded, but there was an error processing the response.</p>
                    <p>Please check your dashboard to confirm the book was returned.</p>
                    <p class="small text-muted">Error: ${error.message || 'Unknown error'}</p>
                </div>
            `;
        }
        // Don't show error toast - transaction might have succeeded
    }
}

// Load Blockchain Stats
async function loadBlockchainStats() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/admin/stats?node_id=node1`);
        const data = await response.json();
        
        const statsDiv = document.getElementById('blockchainStats');
        
        let html = '<div class="row">';
        html += `<div class="col-md-6"><div class="card"><div class="card-body">`;
        html += `<h6>Blockchain Statistics</h6>`;
        html += `<p><strong>Chain Length:</strong> ${data.chain_length || 0} blocks</p>`;
        html += `<p><strong>Total Transactions:</strong> ${data.total_transactions || 0}</p>`;
        html += `<p><strong>Pending Transactions:</strong> ${data.pending_transactions || 0}</p>`;
        html += `<p><strong>Is Valid:</strong> <span class="badge ${data.is_valid ? 'bg-success' : 'bg-danger'}">${data.is_valid ? 'Yes' : 'No'}</span></p>`;
        html += '</div></div></div>';
        
        html += `<div class="col-md-6"><div class="card"><div class="card-body">`;
        html += `<h6>Transaction Types</h6>`;
        if (data.transaction_types) {
            for (const [type, count] of Object.entries(data.transaction_types)) {
                html += `<p><strong>${type}:</strong> ${count}</p>`;
            }
        }
        html += '</div></div></div>';
        html += '</div>';
        
        statsDiv.innerHTML = html;
    } catch (error) {
        document.getElementById('blockchainStats').innerHTML = 
            '<div class="alert alert-danger">Error loading blockchain stats. Make sure the server is running.</div>';
    }
}

// ==================== ADMIN FUNCTIONS ====================

// Load Admin Panel
async function loadAdminPanel() {
    const nodeId = document.getElementById('adminNodeIdInput')?.value || 'node1';
    document.getElementById('adminNodeId').textContent = nodeId;
    
    // Load initial stats
    await loadAdminStats();
    await validateChain();
    await loadPendingTransactions();
}

// Get Node ID from input
function getAdminNodeId() {
    return document.getElementById('adminNodeIdInput')?.value || 'node1';
}

// Load Full Chain
async function loadAdminChain() {
    try {
        const nodeId = getAdminNodeId();
        const resultsDiv = document.getElementById('adminResults');
        resultsDiv.innerHTML = '<p class="text-muted">Loading blockchain data...</p>';
        
        const response = await fetch(`${API_BASE_URL}/api/admin/chain?node_id=${nodeId}`, {
            credentials: 'include'  // Include cookies for authentication
        });
        
        let data;
        try {
            data = await response.json();
        } catch (jsonError) {
            // If response is not JSON, get text
            const text = await response.text();
            throw new Error(`Invalid JSON response: ${text.substring(0, 200)}`);
        }
        
        if (response.ok && data.chain) {
            let html = '<h5><i class="fas fa-link"></i> Full Blockchain</h5>';
            html += `<p><strong>Chain Length:</strong> ${data.length || 0} blocks</p>`;
            html += `<p><strong>Total Transactions:</strong> ${data.total_transactions || 0}</p>`;
            html += `<p><strong>Node ID:</strong> ${data.node_id || nodeId}</p>`;
            html += '<hr>';
            
            if (data.chain && data.chain.length > 0) {
                html += '<div class="table-responsive"><table class="table table-striped table-sm">';
                html += '<thead><tr><th>Index</th><th>Timestamp</th><th>Transactions</th><th>Hash</th><th>Previous Hash</th></tr></thead><tbody>';
                
                data.chain.forEach(block => {
                    const txCount = block.transactions ? block.transactions.length : 0;
                    const timestamp = block.timestamp || 0;
                    const hash = block.hash || 'N/A';
                    const prevHash = block.previous_hash || 'Genesis';
                    
                    html += `<tr>`;
                    html += `<td>${block.index || 0}</td>`;
                    html += `<td>${timestamp > 0 ? new Date(timestamp * 1000).toLocaleString() : 'N/A'}</td>`;
                    html += `<td>${txCount}</td>`;
                    html += `<td><code class="small">${hash.length > 20 ? hash.substring(0, 20) + '...' : hash}</code></td>`;
                    html += `<td><code class="small">${prevHash !== 'Genesis' && prevHash.length > 20 ? prevHash.substring(0, 20) + '...' : prevHash}</code></td>`;
                    html += `</tr>`;
                });
                
                html += '</tbody></table></div>';
                
                // Show transaction details in expandable sections
                html += '<hr><h6>Transaction Details</h6>';
                html += '<div class="accordion" id="transactionAccordion">';
                
                data.chain.forEach((block, blockIdx) => {
                    if (block.transactions && block.transactions.length > 0) {
                        html += `<div class="accordion-item">`;
                        html += `<h2 class="accordion-header" id="heading${blockIdx}">`;
                        html += `<button class="accordion-button collapsed" type="button" data-bs-toggle="collapse" data-bs-target="#collapse${blockIdx}">`;
                        html += `Block ${block.index || blockIdx} - ${block.transactions.length} transaction(s)`;
                        html += `</button></h2>`;
                        html += `<div id="collapse${blockIdx}" class="accordion-collapse collapse" data-bs-parent="#transactionAccordion">`;
                        html += `<div class="accordion-body">`;
                        html += '<table class="table table-sm"><thead><tr><th>Type</th><th>User</th><th>Book</th><th>Library</th><th>Date</th></tr></thead><tbody>';
                        
                        block.transactions.forEach(tx => {
                            html += `<tr>`;
                            html += `<td><span class="badge bg-primary">${tx.transaction_type || 'N/A'}</span></td>`;
                            html += `<td>${tx.user_id || 'N/A'}</td>`;
                            html += `<td>${tx.book_id || 'N/A'}</td>`;
                            html += `<td>${tx.library_id || 'N/A'}</td>`;
                            html += `<td>${tx.timestamp ? new Date(tx.timestamp * 1000).toLocaleString() : 'N/A'}</td>`;
                            html += `</tr>`;
                        });
                        
                        html += '</tbody></table></div></div></div>';
                    }
                });
                
                html += '</div>';
            } else {
                html += '<p class="text-muted">No blocks found in the chain.</p>';
            }
            
            resultsDiv.innerHTML = html;
            showToast('Blockchain loaded successfully', 'success');
            
            // Update chain length
            const chainLengthEl = document.getElementById('adminChainLength');
            if (chainLengthEl) {
                chainLengthEl.textContent = data.length || 0;
            }
        } else {
            // Handle different error scenarios
            let errorMsg = 'Failed to load chain';
            let errorDetails = '';
            
            if (!response.ok) {
                if (response.status === 401) {
                    errorMsg = 'Authentication required. Please log in again.';
                } else if (response.status === 400) {
                    errorMsg = data.error || 'Bad request. Ethereum blockchain may not be configured.';
                } else if (response.status === 500) {
                    errorMsg = data.error || 'Server error occurred.';
                    if (data.traceback) {
                        errorDetails = `<pre class="small text-muted mt-2" style="max-height: 200px; overflow-y: auto;">${data.traceback}</pre>`;
                    }
                } else {
                    errorMsg = data.error || `HTTP ${response.status}: Failed to load chain`;
                }
            } else if (!data.chain) {
                errorMsg = 'Invalid response format: chain data not found';
                errorDetails = `<pre class="small text-muted mt-2">Response: ${JSON.stringify(data, null, 2)}</pre>`;
            }
            
            resultsDiv.innerHTML = `<div class="alert alert-danger">
                <h6><i class="fas fa-exclamation-circle"></i> Error</h6>
                <p><strong>${errorMsg}</strong></p>
                ${errorDetails}
            </div>`;
            showToast(errorMsg, 'error');
            console.error('Chain load error:', { response, data, status: response.status });
        }
    } catch (error) {
        console.error('Error loading chain:', error);
        const resultsDiv = document.getElementById('adminResults');
        resultsDiv.innerHTML = `<div class="alert alert-danger">
            <h6><i class="fas fa-exclamation-circle"></i> Error</h6>
            <p><strong>Error: ${error.message || 'Unknown error'}</strong></p>
            <p class="small text-muted">Check browser console for details.</p>
        </div>`;
        showToast('Error connecting to server', 'error');
    }
}

// Validate Chain
async function validateChain() {
    try {
        const nodeId = getAdminNodeId();
        const response = await fetch(`${API_BASE_URL}/api/admin/validate?node_id=${nodeId}`);
        const data = await response.json();
        
        const statusDiv = document.getElementById('adminChainStatus');
        const resultsDiv = document.getElementById('adminResults');
        
        if (response.ok) {
            const isValid = data.valid;
            statusDiv.textContent = isValid ? 'Valid ✓' : 'Invalid ✗';
            statusDiv.parentElement.parentElement.className = isValid ? 
                'card bg-success text-white' : 'card bg-danger text-white';
            
            let html = '<h5><i class="fas fa-check-circle"></i> Chain Validation</h5>';
            html += `<p><strong>Status:</strong> <span class="badge ${isValid ? 'bg-success' : 'bg-danger'}">${isValid ? 'Valid' : 'Invalid'}</span></p>`;
            html += `<p><strong>Chain Length:</strong> ${data.chain_length} blocks</p>`;
            html += `<p><strong>Node ID:</strong> ${data.node_id}</p>`;
            
            resultsDiv.innerHTML = html;
            showToast(isValid ? 'Chain is valid' : 'Chain validation failed', isValid ? 'success' : 'error');
        } else {
            resultsDiv.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
            showToast(data.error || 'Failed to validate chain', 'error');
        }
    } catch (error) {
        document.getElementById('adminResults').innerHTML = 
            `<div class="alert alert-danger">Error: ${error.message}</div>`;
        showToast('Error connecting to server', 'error');
    }
}

// Load Pending Transactions
async function loadPendingTransactions() {
    try {
        const nodeId = getAdminNodeId();
        const response = await fetch(`${API_BASE_URL}/api/admin/pending-transactions?node_id=${nodeId}`);
        const data = await response.json();
        
        const pendingDiv = document.getElementById('adminPendingTx');
        const resultsDiv = document.getElementById('adminResults');
        
        if (response.ok) {
            const count = data.count || 0;
            pendingDiv.textContent = count;
            
            let html = '<h5><i class="fas fa-clock"></i> Pending Transactions</h5>';
            html += `<p><strong>Count:</strong> ${count}</p>`;
            
            if (count > 0) {
                html += '<div class="table-responsive"><table class="table table-striped table-sm">';
                html += '<thead><tr><th>Type</th><th>User ID</th><th>Book ID</th><th>Library</th><th>Timestamp</th></tr></thead><tbody>';
                
                data.pending_transactions.forEach(tx => {
                    html += `<tr>`;
                    html += `<td><span class="badge bg-primary">${tx.transaction_type}</span></td>`;
                    html += `<td>${tx.user_id}</td>`;
                    html += `<td>${tx.book_id}</td>`;
                    html += `<td>${tx.library_id || 'N/A'}</td>`;
                    html += `<td>${new Date(tx.timestamp * 1000).toLocaleString()}</td>`;
                    html += `</tr>`;
                });
                
                html += '</tbody></table></div>';
            } else {
                html += '<p class="text-muted">No pending transactions</p>';
            }
            
            resultsDiv.innerHTML = html;
            showToast('Pending transactions loaded', 'success');
        } else {
            resultsDiv.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
            showToast(data.error || 'Failed to load pending transactions', 'error');
        }
    } catch (error) {
        document.getElementById('adminResults').innerHTML = 
            `<div class="alert alert-danger">Error: ${error.message}</div>`;
        showToast('Error connecting to server', 'error');
    }
}

// Mine Block
async function mineBlock() {
    try {
        const nodeId = getAdminNodeId();
        const response = await fetch(`${API_BASE_URL}/api/admin/mine`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ node_id: nodeId })
        });
        
        const data = await response.json();
        const resultsDiv = document.getElementById('adminResults');
        
        if (response.ok) {
            let html = '<h5><i class="fas fa-hammer"></i> Block Mined</h5>';
            html += `<p class="text-success"><strong>Success!</strong> ${data.message}</p>`;
            html += `<p><strong>Block Index:</strong> ${data.block.index}</p>`;
            html += `<p><strong>Block Hash:</strong> <code class="small">${data.block.hash}</code></p>`;
            html += `<p><strong>Transactions in Block:</strong> ${data.block.transactions.length}</p>`;
            html += `<p><strong>Timestamp:</strong> ${new Date(data.block.timestamp * 1000).toLocaleString()}</p>`;
            
            resultsDiv.innerHTML = html;
            showToast('Block mined successfully!', 'success');
            
            // Refresh stats
            await loadAdminPanel();
        } else {
            resultsDiv.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
            showToast(data.error || 'Failed to mine block', 'error');
        }
    } catch (error) {
        document.getElementById('adminResults').innerHTML = 
            `<div class="alert alert-danger">Error: ${error.message}</div>`;
        showToast('Error connecting to server', 'error');
    }
}

// Process Fines
async function processFines() {
    try {
        const nodeId = getAdminNodeId();
        const response = await fetch(`${API_BASE_URL}/api/admin/process-fines`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ 
                node_id: nodeId,
                library_id: 'library1' // Default library
            })
        });
        
        const data = await response.json();
        const resultsDiv = document.getElementById('adminResults');
        
        if (response.ok) {
            let html = '<h5><i class="fas fa-dollar-sign"></i> Process Fines</h5>';
            html += `<p class="text-success"><strong>${data.message}</strong></p>`;
            
            if (data.fines && data.fines.length > 0) {
                html += `<p><strong>Fines Processed:</strong> ${data.fines.length}</p>`;
                html += '<div class="table-responsive"><table class="table table-striped table-sm">';
                html += '<thead><tr><th>User ID</th><th>Book ID</th><th>Fine Amount</th><th>Days Overdue</th></tr></thead><tbody>';
                
                data.fines.forEach(fine => {
                    html += `<tr>`;
                    html += `<td>${fine.user_id}</td>`;
                    html += `<td>${fine.book_id}</td>`;
                    html += `<td>$${fine.amount.toFixed(2)}</td>`;
                    html += `<td>${fine.days_overdue || 'N/A'}</td>`;
                    html += `</tr>`;
                });
                
                html += '</tbody></table></div>';
                
                if (data.block) {
                    html += `<p><strong>Block Mined:</strong> Block #${data.block.index}</p>`;
                }
            } else {
                html += '<p class="text-muted">No overdue books found</p>';
            }
            
            resultsDiv.innerHTML = html;
            showToast(data.message, 'success');
            
            // Refresh stats
            await loadAdminPanel();
        } else {
            resultsDiv.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
            showToast(data.error || 'Failed to process fines', 'error');
        }
    } catch (error) {
        document.getElementById('adminResults').innerHTML = 
            `<div class="alert alert-danger">Error: ${error.message}</div>`;
        showToast('Error connecting to server', 'error');
    }
}

// Load Admin Stats
async function loadAdminStats() {
    try {
        const nodeId = getAdminNodeId();
        const response = await fetch(`${API_BASE_URL}/api/admin/stats?node_id=${nodeId}`);
        const data = await response.json();
        
        const statsDiv = document.getElementById('adminStatsContent');
        
        if (response.ok) {
            let html = '<div class="list-group">';
            html += `<div class="list-group-item"><strong>Chain Length:</strong> ${data.chain_length || 0} blocks</div>`;
            html += `<div class="list-group-item"><strong>Total Transactions:</strong> ${data.total_transactions || 0}</div>`;
            html += `<div class="list-group-item"><strong>Pending Transactions:</strong> ${data.pending_transactions || 0}</div>`;
            html += `<div class="list-group-item"><strong>Is Valid:</strong> <span class="badge ${data.is_valid ? 'bg-success' : 'bg-danger'}">${data.is_valid ? 'Yes' : 'No'}</span></div>`;
            
            if (data.transaction_types) {
                html += '<div class="list-group-item"><strong>Transaction Types:</strong><ul class="mb-0 mt-2">';
                for (const [type, count] of Object.entries(data.transaction_types)) {
                    html += `<li>${type}: ${count}</li>`;
                }
                html += '</ul></div>';
            }
            
            html += '</div>';
            statsDiv.innerHTML = html;
            
            // Update dashboard stats
            document.getElementById('adminChainLength').textContent = data.chain_length || 0;
            document.getElementById('adminPendingTx').textContent = data.pending_transactions || 0;
        } else {
            statsDiv.innerHTML = `<div class="alert alert-danger">Error: ${data.error}</div>`;
        }
    } catch (error) {
        document.getElementById('adminStatsContent').innerHTML = 
            `<div class="alert alert-danger">Error: ${error.message}</div>`;
    }
}

// Load Books Management (Admin)
async function loadBooksManagement() {
    try {
        // Load stats
        const nodeId = 'node1';
        const statsResponse = await fetch(`${API_BASE_URL}/api/admin/stats?node_id=${nodeId}`);
        
        if (statsResponse.ok) {
            const statsData = await statsResponse.json();
            
            // Calculate stats
            const totalBorrows = statsData.transaction_types?.borrow || 0;
            const totalReturns = statsData.transaction_types?.return || 0;
            const currentlyBorrowed = totalBorrows - totalReturns;
            
            document.getElementById('borrowedBooks').textContent = currentlyBorrowed;
            document.getElementById('totalBooks').textContent = totalBorrows;
            document.getElementById('availableBooks').textContent = 'N/A'; // Would need book catalog
        }
        
        // Load active borrowings with due dates from contract state
        const borrowingsResponse = await fetch(`${API_BASE_URL}/api/admin/active-borrowings`, {
            credentials: 'include'
        });
        
        const borrowingsDiv = document.getElementById('activeBorrowingsList');
        
        if (borrowingsResponse.ok) {
            const borrowingsData = await borrowingsResponse.json();
            const borrowingsList = borrowingsData.active_borrowings || [];
            
            if (borrowingsList.length > 0) {
                let html = '<div class="table-responsive"><table class="table table-striped">';
                html += '<thead><tr><th>User ID</th><th>Book ID</th><th>Library</th><th>Borrow Date</th><th>Due Date</th><th>Status</th></tr></thead><tbody>';
                
                borrowingsList.forEach(borrowing => {
                    // Handle due_date - it's a timestamp from the contract
                    let dueDate = null;
                    let dueDateStr = 'N/A';
                    let isOverdue = false;
                    
                    if (borrowing.due_date) {
                        const dueTimestamp = typeof borrowing.due_date === 'number' 
                            ? borrowing.due_date 
                            : parseInt(borrowing.due_date);
                        
                        if (!isNaN(dueTimestamp) && dueTimestamp > 0) {
                            dueDate = new Date(dueTimestamp * 1000);
                            if (!isNaN(dueDate.getTime())) {
                                dueDateStr = dueDate.toLocaleDateString();
                                const now = new Date();
                                isOverdue = dueDate < now;
                            }
                        }
                    }
                    
                    // Format borrow date
                    const borrowTimestamp = borrowing.borrow_timestamp || 0;
                    const borrowDate = borrowTimestamp > 0 
                        ? new Date(borrowTimestamp * 1000).toLocaleDateString() 
                        : 'N/A';
                    
                    html += `<tr>`;
                    html += `<td>${borrowing.user_id}</td>`;
                    html += `<td>${borrowing.book_id}</td>`;
                    html += `<td>${borrowing.library_id || 'N/A'}</td>`;
                    html += `<td>${borrowDate}</td>`;
                    html += `<td>${dueDateStr}</td>`;
                    html += `<td><span class="badge bg-${isOverdue ? 'danger' : 'success'}">${isOverdue ? 'Overdue' : 'Active'}</span></td>`;
                    html += `</tr>`;
                });
                
                html += '</tbody></table></div>';
                borrowingsDiv.innerHTML = html;
            } else {
                borrowingsDiv.innerHTML = '<p class="text-muted">No active borrowings found.</p>';
            }
        } else {
            const errorData = await borrowingsResponse.json().catch(() => ({}));
            borrowingsDiv.innerHTML = `<p class="text-danger">Error loading active borrowings: ${errorData.error || 'Unknown error'}</p>`;
        }
        
        // Setup search
        const searchInput = document.getElementById('bookSearchInput');
        if (searchInput) {
            searchInput.addEventListener('input', function() {
                const searchTerm = this.value.trim();
                if (searchTerm.length > 0) {
                    searchBooks(searchTerm);
                } else {
                    document.getElementById('bookSearchResults').innerHTML = '<p class="text-muted">Enter search term to find books</p>';
                }
            });
        }
    } catch (error) {
        console.error('Error loading books management:', error);
        document.getElementById('activeBorrowingsList').innerHTML = 
            '<p class="text-danger">Error loading books management.</p>';
    }
}

// Search Books
async function searchBooks(searchTerm) {
    try {
        const nodeId = 'node1';
        const chainResponse = await fetch(`${API_BASE_URL}/api/admin/chain?node_id=${nodeId}`);
        
        if (chainResponse.ok) {
            const chainData = await chainResponse.json();
            const results = [];
            
            // Search through all transactions
            chainData.chain.forEach(block => {
                block.transactions.forEach(tx => {
                    if (tx.book_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
                        tx.user_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
                        (tx.library_id && tx.library_id.toLowerCase().includes(searchTerm.toLowerCase()))) {
                        results.push(tx);
                    }
                });
            });
            
            const resultsDiv = document.getElementById('bookSearchResults');
            if (results.length > 0) {
                let html = '<div class="table-responsive"><table class="table table-striped table-sm">';
                html += '<thead><tr><th>Type</th><th>User ID</th><th>Book ID</th><th>Library</th><th>Date</th></tr></thead><tbody>';
                
                results.slice(0, 20).forEach(tx => {
                    html += `<tr>`;
                    html += `<td><span class="badge bg-primary">${tx.transaction_type}</span></td>`;
                    html += `<td>${tx.user_id}</td>`;
                    html += `<td>${tx.book_id}</td>`;
                    html += `<td>${tx.library_id || 'N/A'}</td>`;
                    html += `<td>${new Date(tx.timestamp * 1000).toLocaleString()}</td>`;
                    html += `</tr>`;
                });
                
                html += '</tbody></table></div>';
                if (results.length > 20) {
                    html += `<p class="text-muted">Showing 20 of ${results.length} results</p>`;
                }
                resultsDiv.innerHTML = html;
            } else {
                resultsDiv.innerHTML = '<p class="text-muted">No results found.</p>';
            }
        }
    } catch (error) {
        console.error('Error searching books:', error);
    }
}

// Load Fines Management (Admin)
async function loadFinesManagement() {
    try {
        const nodeId = 'node1';
        const chainResponse = await fetch(`${API_BASE_URL}/api/admin/chain?node_id=${nodeId}`);
        
        if (chainResponse.ok) {
            const chainData = await chainResponse.json();
            const fines = [];
            const overdueBooks = [];
            const usersWithFines = new Set();
            let totalFines = 0;
            
            // Extract all fine transactions and overdue books
            chainData.chain.forEach(block => {
                block.transactions.forEach(tx => {
                    if (tx.transaction_type === 'fine') {
                        fines.push(tx);
                        totalFines += tx.amount || 0;
                        if (tx.user_id) usersWithFines.add(tx.user_id);
                    }
                    
                    // Skip system/genesis transactions
                    if (tx.user_id === 'system' || tx.user_id === 'genesis' || 
                        tx.book_id === 'genesis' || tx.library_id === 'system') {
                        return;
                    }
                    
                    if (tx.transaction_type === 'borrow' && tx.due_date) {
                        const dueDate = new Date(tx.due_date * 1000);
                        const now = new Date();
                        // Check if returned
                        let isReturned = false;
                        chainData.chain.forEach(b => {
                            b.transactions.forEach(t => {
                                if (t.transaction_type === 'return' && 
                                    t.book_id === tx.book_id && 
                                    t.user_id === tx.user_id &&
                                    t.timestamp > tx.timestamp) {
                                    isReturned = true;
                                }
                            });
                        });
                        if (dueDate < now && !isReturned) {
                            overdueBooks.push(tx);
                        }
                    }
                });
            });
            
            // Update stats
            document.getElementById('totalFines').textContent = `$${totalFines.toFixed(2)}`;
            document.getElementById('overdueBooks').textContent = overdueBooks.length;
            document.getElementById('usersWithFines').textContent = usersWithFines.size;
            
            // Show overdue books
            const overdueDiv = document.getElementById('overdueBooksList');
            if (overdueBooks.length > 0) {
                let html = '<div class="table-responsive"><table class="table table-striped">';
                html += '<thead><tr><th>User ID</th><th>Book ID</th><th>Library</th><th>Due Date</th><th>Days Overdue</th></tr></thead><tbody>';
                
                overdueBooks.forEach(book => {
                    const dueDate = new Date(book.due_date * 1000);
                    const now = new Date();
                    const daysOverdue = Math.floor((now - dueDate) / (1000 * 60 * 60 * 24));
                    
                    html += `<tr>`;
                    html += `<td>${book.user_id}</td>`;
                    html += `<td>${book.book_id}</td>`;
                    html += `<td>${book.library_id || 'N/A'}</td>`;
                    html += `<td>${dueDate.toLocaleDateString()}</td>`;
                    html += `<td><span class="badge bg-danger">${daysOverdue} days</span></td>`;
                    html += `</tr>`;
                });
                
                html += '</tbody></table></div>';
                overdueDiv.innerHTML = html;
            } else {
                overdueDiv.innerHTML = '<p class="text-muted">No overdue books found.</p>';
            }
            
            // Show all fines
            const finesDiv = document.getElementById('allFinesList');
            if (fines.length > 0) {
                let html = '<div class="table-responsive"><table class="table table-striped">';
                html += '<thead><tr><th>User ID</th><th>Book ID</th><th>Amount</th><th>Date</th><th>Library</th></tr></thead><tbody>';
                
                fines.forEach(fine => {
                    html += `<tr>`;
                    html += `<td>${fine.user_id}</td>`;
                    html += `<td>${fine.book_id}</td>`;
                    html += `<td>$${(fine.amount || 0).toFixed(2)}</td>`;
                    html += `<td>${new Date(fine.timestamp * 1000).toLocaleDateString()}</td>`;
                    html += `<td>${fine.library_id || 'N/A'}</td>`;
                    html += `</tr>`;
                });
                
                html += '</tbody></table></div>';
                finesDiv.innerHTML = html;
            } else {
                finesDiv.innerHTML = '<p class="text-muted">No fines recorded.</p>';
            }
        }
    } catch (error) {
        console.error('Error loading fines management:', error);
        document.getElementById('overdueBooksList').innerHTML = 
            '<p class="text-danger">Error loading fines management.</p>';
    }
}

// Load Available Books
async function loadAvailableBooks() {
    try {
        const tableBody = document.getElementById('availableBooksTable');
        tableBody.innerHTML = '<tr><td colspan="8" class="text-center">Loading available books...</td></tr>';
        
        const response = await fetch(`${API_BASE_URL}/api/books/available?node_id=node1`, {
            credentials: 'include'
        });
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.error || `HTTP ${response.status}: Failed to load available books`);
        }
        
        const data = await response.json();
        console.log('Available books response:', data);
        
        if (data.success) {
            // Update statistics
            document.getElementById('totalAvailableBooks').textContent = data.total_available || 0;
            document.getElementById('totalBooksCount').textContent = data.total_books || 0;
            document.getElementById('borrowedBooksCount').textContent = data.borrowed_count || 0;
            
            // Check if CSV was loaded
            if (data.total_books === 0 && data.debug) {
                tableBody.innerHTML = `<tr><td colspan="8" class="text-center text-warning">
                    <p>No books loaded from CSV file.</p>
                    <p class="small">Debug info: ${JSON.stringify(data.debug)}</p>
                    <p class="small">Please ensure books.csv exists in the project directory.</p>
                </td></tr>`;
                showToast('No books found in CSV file. Check server logs for details.', 'warning');
                return;
            }
            
            // Display books table
            if (data.available_books && data.available_books.length > 0) {
                let html = '';
                
                data.available_books.forEach(book => {
                    const libraryName = getLibraryName(book.library_id);
                    const title = book.title || 'N/A';
                    const authors = book.authors || 'N/A';
                    const rating = book.average_rating ? parseFloat(book.average_rating).toFixed(2) : 'N/A';
                    const pages = book.num_pages || 'N/A';
                    
                    // Escape special characters for onclick
                    const bookJson = JSON.stringify(book).replace(/"/g, '&quot;').replace(/'/g, '&#39;');
                    
                    html += `<tr class="book-row">`;
                    html += `<td><strong>${book.book_id}</strong></td>`;
                    html += `<td><a href="javascript:void(0)" onclick="showBookDetails(${bookJson})" class="text-decoration-none">${title.length > 50 ? title.substring(0, 50) + '...' : title}</a></td>`;
                    html += `<td>${authors.length > 30 ? authors.substring(0, 30) + '...' : authors}</td>`;
                    html += `<td>${rating !== 'N/A' ? '<span class="badge bg-info">' + rating + '</span>' : 'N/A'}</td>`;
                    html += `<td>${pages}</td>`;
                    html += `<td>${libraryName}</td>`;
                    html += `<td><span class="badge bg-success">${book.status}</span></td>`;
                    html += `<td>`;
                    const role = sessionStorage.getItem('role');
                    if (role === 'user') {
                        html += `<button class="btn btn-sm btn-primary" onclick="quickBorrow('${book.book_id}', '${book.library_id}')">`;
                        html += `<i class="fas fa-book-reader"></i> Borrow</button>`;
                    } else {
                        html += `<button class="btn btn-sm btn-info me-1" onclick="viewBookHistory('${book.book_id}')">`;
                        html += `<i class="fas fa-history"></i> History</button>`;
                        html += `<button class="btn btn-sm btn-secondary" onclick="showBookDetails(${bookJson})">`;
                        html += `<i class="fas fa-info-circle"></i> Details</button>`;
                    }
                    html += `</td>`;
                    html += `</tr>`;
                });
                
                tableBody.innerHTML = html;
                showToast(`Loaded ${data.available_books.length} available books`, 'success');
            } else {
                tableBody.innerHTML = '<tr><td colspan="8" class="text-center text-muted">No available books found. All books may be currently borrowed.</td></tr>';
            }
        } else {
            throw new Error(data.error || 'Failed to load available books');
        }
    } catch (error) {
        console.error('Error loading available books:', error);
        const errorMsg = error.message || 'Unknown error occurred';
        document.getElementById('availableBooksTable').innerHTML = 
            `<tr><td colspan="8" class="text-center text-danger">
                <p>Error loading available books.</p>
                <p class="small">${errorMsg}</p>
                <p class="small">Please check the browser console for more details.</p>
            </td></tr>`;
        showToast('Error loading available books: ' + errorMsg, 'error');
    }
}

// Filter available books
function filterAvailableBooks() {
    const searchTerm = document.getElementById('availableBooksSearch').value.toLowerCase();
    const rows = document.querySelectorAll('#availableBooksTable .book-row');
    
    rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        if (text.includes(searchTerm)) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
}

// Helper function to get library name
function getLibraryName(libraryId) {
    const libraryNames = {
        'library1': 'Library 1 - Central Library',
        'library2': 'Library 2 - North Branch',
        'library3': 'Library 3 - South Branch',
        'library4': 'Library 4 - East Branch'
    };
    return libraryNames[libraryId] || libraryId;
}

// Quick borrow function for users
function quickBorrow(bookId, libraryId) {
    const userId = sessionStorage.getItem('user_id');
    if (!userId) {
        showToast('Please log in to borrow books', 'error');
        return;
    }
    
    // Switch to borrow section first
    const borrowSection = document.querySelector('[data-section="borrow"]');
    if (borrowSection) {
        borrowSection.click();
        
        // Wait a bit for section to load, then fill form
        setTimeout(() => {
            const userIdInput = document.querySelector('input[name="user_id"]');
            const bookIdInput = document.querySelector('input[name="book_id"]');
            const librarySelect = document.querySelector('select[name="library_id"]');
            
            if (userIdInput) userIdInput.value = userId;
            if (bookIdInput) bookIdInput.value = bookId;
            if (librarySelect) librarySelect.value = libraryId;
            
            showToast(`Form filled for ${bookId}. Please review and submit.`, 'info');
        }, 100);
    } else {
        showToast('Borrow section not found', 'error');
    }
}

// View book history (for admins)
async function viewBookHistory(bookId) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/user/book-history/${bookId}?node_id=node1`, {
            credentials: 'include'
        });
        
        if (response.ok) {
            const data = await response.json();
            let historyHtml = '<div class="modal fade" id="bookHistoryModal" tabindex="-1">';
            historyHtml += '<div class="modal-dialog modal-lg"><div class="modal-content">';
            historyHtml += '<div class="modal-header"><h5 class="modal-title">Book History: ' + bookId + '</h5>';
            historyHtml += '<button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>';
            historyHtml += '<div class="modal-body">';
            
            if (data.history && data.history.length > 0) {
                historyHtml += '<div class="table-responsive"><table class="table table-striped">';
                historyHtml += '<thead><tr><th>Type</th><th>User</th><th>Library</th><th>Date</th><th>Due Date</th></tr></thead><tbody>';
                
                data.history.forEach(tx => {
                    historyHtml += '<tr>';
                    historyHtml += `<td><span class="badge bg-${getTransactionBadgeColor(tx.transaction_type)}">${tx.transaction_type}</span></td>`;
                    historyHtml += `<td>${tx.user_id}</td>`;
                    historyHtml += `<td>${tx.library_id || 'N/A'}</td>`;
                    historyHtml += `<td>${new Date(tx.timestamp * 1000).toLocaleString()}</td>`;
                    historyHtml += `<td>${tx.due_date ? new Date(tx.due_date * 1000).toLocaleDateString() : 'N/A'}</td>`;
                    historyHtml += '</tr>';
                });
                
                historyHtml += '</tbody></table></div>';
            } else {
                historyHtml += '<p class="text-muted">No history found for this book.</p>';
            }
            
            historyHtml += '</div><div class="modal-footer">';
            historyHtml += '<button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>';
            historyHtml += '</div></div></div></div>';
            
            // Remove existing modal if any
            const existingModal = document.getElementById('bookHistoryModal');
            if (existingModal) {
                existingModal.remove();
            }
            
            // Add modal to body
            document.body.insertAdjacentHTML('beforeend', historyHtml);
            
            // Show modal
            const modal = new bootstrap.Modal(document.getElementById('bookHistoryModal'));
            modal.show();
        } else {
            showToast('Error loading book history', 'error');
        }
    } catch (error) {
        console.error('Error loading book history:', error);
        showToast('Error loading book history', 'error');
    }
}

// Helper function for transaction badge colors
function getTransactionBadgeColor(type) {
    const colors = {
        'borrow': 'primary',
        'return': 'success',
        'renew': 'info',
        'fine': 'danger'
    };
    return colors[type] || 'secondary';
}

// Show book details modal
function showBookDetails(book) {
    let detailsHtml = '<div class="modal fade" id="bookDetailsModal" tabindex="-1">';
    detailsHtml += '<div class="modal-dialog modal-lg"><div class="modal-content">';
    detailsHtml += '<div class="modal-header bg-primary text-white">';
    detailsHtml += '<h5 class="modal-title"><i class="fas fa-book"></i> Book Details</h5>';
    detailsHtml += '<button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>';
    detailsHtml += '</div><div class="modal-body">';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Book ID:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.book_id}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Title:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.title || 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Authors:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.authors || 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Average Rating:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.average_rating ? parseFloat(book.average_rating).toFixed(2) + ' ⭐' : 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>ISBN:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.isbn || 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>ISBN-13:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.isbn13 || 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Pages:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.num_pages || 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Language:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.language_code || 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Publisher:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.publisher || 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Publication Date:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.publication_date || 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Ratings Count:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.ratings_count ? parseInt(book.ratings_count).toLocaleString() : 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Text Reviews:</strong></div>';
    detailsHtml += `<div class="col-md-6">${book.text_reviews_count ? parseInt(book.text_reviews_count).toLocaleString() : 'N/A'}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Current Library:</strong></div>';
    detailsHtml += `<div class="col-md-6">${getLibraryName(book.library_id)}</div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '<div class="row mb-3">';
    detailsHtml += '<div class="col-md-6"><strong>Status:</strong></div>';
    detailsHtml += `<div class="col-md-6"><span class="badge bg-success">${book.status || 'Available'}</span></div>`;
    detailsHtml += '</div>';
    
    detailsHtml += '</div><div class="modal-footer">';
    const role = sessionStorage.getItem('role');
    if (role === 'user') {
        detailsHtml += `<button type="button" class="btn btn-primary" onclick="quickBorrow('${book.book_id}', '${book.library_id}'); bootstrap.Modal.getInstance(document.getElementById('bookDetailsModal')).hide();">`;
        detailsHtml += '<i class="fas fa-book-reader"></i> Borrow This Book</button>';
    }
    detailsHtml += '<button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>';
    detailsHtml += '</div></div></div></div>';
    
    // Remove existing modal if any
    const existingModal = document.getElementById('bookDetailsModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Add modal to body
    document.body.insertAdjacentHTML('beforeend', detailsHtml);
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('bookDetailsModal'));
    modal.show();
}

// Show Toast Notification
function showToast(message, type = 'info') {
    const toast = document.getElementById('toast');
    const toastBody = toast.querySelector('.toast-body');
    const toastHeader = toast.querySelector('.toast-header strong');
    
    toastBody.textContent = message;
    
    // Remove existing type classes
    toast.classList.remove('text-bg-primary', 'text-bg-success', 'text-bg-danger', 'text-bg-warning', 'text-bg-info');
    
    if (type === 'success') {
        toastHeader.textContent = 'Success';
        toast.classList.add('text-bg-success');
    } else if (type === 'error') {
        toastHeader.textContent = 'Error';
        toast.classList.add('text-bg-danger');
    } else if (type === 'warning') {
        toastHeader.textContent = 'Warning';
        toast.classList.add('text-bg-warning');
    } else {
        toastHeader.textContent = 'Info';
        toast.classList.add('text-bg-info');
    }
    
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
}

