// Payment Approval Admin JavaScript

document.addEventListener('DOMContentLoaded', function() {
    // Initialize payment approval functionality
    initializePaymentApproval();
    
    // Add bulk action enhancements
    enhanceBulkActions();
    
    // Add quick filters
    addQuickFilters();
    
    // Add keyboard shortcuts
    addKeyboardShortcuts();
});

function initializePaymentApproval() {
    // Add click handlers for approval buttons
    const approvalButtons = document.querySelectorAll('.approval-actions .button');
    
    approvalButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            if (this.classList.contains('approve-btn')) {
                handleApprovalClick(e, 'approve');
            } else if (this.classList.contains('reject-btn')) {
                handleApprovalClick(e, 'reject');
            }
        });
    });
    
    // Add screenshot preview functionality
    const screenshots = document.querySelectorAll('.screenshot-thumbnail');
    screenshots.forEach(screenshot => {
        screenshot.addEventListener('click', function(e) {
            e.preventDefault();
            showScreenshotModal(this.src);
        });
    });
}

function handleApprovalClick(e, action) {
    const paymentId = this.closest('tr').dataset.paymentId || 
                     this.href.split('/').slice(-2, -1)[0];
    
    if (action === 'reject') {
        if (!confirm('Are you sure you want to reject this payment? This action cannot be undone.')) {
            e.preventDefault();
            return false;
        }
    } else if (action === 'approve') {
        if (!confirm('Are you sure you want to approve this payment?')) {
            e.preventDefault();
            return false;
        }
    }
    
    // Add loading state
    this.classList.add('loading');
    this.textContent = action === 'approve' ? 'Approving...' : 'Rejecting...';
}

function showScreenshotModal(imageSrc) {
    // Create modal
    const modal = document.createElement('div');
    modal.className = 'screenshot-modal';
    modal.innerHTML = `
        <div class="modal-overlay">
            <div class="modal-content">
                <div class="modal-header">
                    <h3>Payment Screenshot</h3>
                    <button class="close-btn">&times;</button>
                </div>
                <div class="modal-body">
                    <img src="${imageSrc}" alt="Payment Screenshot" class="modal-image">
                </div>
            </div>
        </div>
    `;
    
    // Add styles
    const style = document.createElement('style');
    style.textContent = `
        .screenshot-modal {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            z-index: 9999;
        }
        .modal-overlay {
            background: rgba(0,0,0,0.8);
            width: 100%;
            height: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .modal-content {
            background: white;
            border-radius: 8px;
            max-width: 90%;
            max-height: 90%;
            overflow: hidden;
        }
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 15px 20px;
            border-bottom: 1px solid #dee2e6;
        }
        .modal-header h3 {
            margin: 0;
        }
        .close-btn {
            background: none;
            border: none;
            font-size: 24px;
            cursor: pointer;
            color: #6c757d;
        }
        .close-btn:hover {
            color: #dc3545;
        }
        .modal-body {
            padding: 20px;
            text-align: center;
        }
        .modal-image {
            max-width: 100%;
            max-height: 70vh;
            border-radius: 4px;
        }
    `;
    
    document.head.appendChild(style);
    document.body.appendChild(modal);
    
    // Close modal functionality
    const closeBtn = modal.querySelector('.close-btn');
    const overlay = modal.querySelector('.modal-overlay');
    
    closeBtn.addEventListener('click', () => removeModal(modal, style));
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            removeModal(modal, style);
        }
    });
    
    // ESC key to close
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            removeModal(modal, style);
        }
    });
}

function removeModal(modal, style) {
    modal.remove();
    style.remove();
}

function enhanceBulkActions() {
    const bulkActionForm = document.querySelector('#changelist-form');
    if (!bulkActionForm) return;
    
    const actionSelect = bulkActionForm.querySelector('select[name="action"]');
    const submitBtn = bulkActionForm.querySelector('input[type="submit"]');
    
    if (actionSelect && submitBtn) {
        // Add confirmation for bulk actions
        submitBtn.addEventListener('click', function(e) {
            const selectedAction = actionSelect.value;
            const checkedBoxes = bulkActionForm.querySelectorAll('input[name="_selected_action"]:checked');
            
            if (checkedBoxes.length === 0) {
                e.preventDefault();
                alert('Please select at least one payment to perform this action.');
                return false;
            }
            
            let confirmMessage = '';
            switch (selectedAction) {
                case 'approve_selected_payments':
                    confirmMessage = `Are you sure you want to approve ${checkedBoxes.length} payment(s)?`;
                    break;
                case 'reject_selected_payments':
                    confirmMessage = `Are you sure you want to reject ${checkedBoxes.length} payment(s)? This action cannot be undone.`;
                    break;
                case 'send_approval_reminders':
                    confirmMessage = `Are you sure you want to send reminders to ${checkedBoxes.length} payment(s)?`;
                    break;
            }
            
            if (confirmMessage && !confirm(confirmMessage)) {
                e.preventDefault();
                return false;
            }
        });
    }
}

function addQuickFilters() {
    const filterContainer = document.querySelector('.filtered');
    if (!filterContainer) return;
    
    // Add quick filter buttons
    const quickFilters = document.createElement('div');
    quickFilters.className = 'quick-filters';
    quickFilters.innerHTML = `
        <div class="quick-filter-buttons">
            <button class="quick-filter-btn" data-filter="pending_approval">Pending Approval</button>
            <button class="quick-filter-btn" data-filter="approved">Approved</button>
            <button class="quick-filter-btn" data-filter="rejected">Rejected</button>
            <button class="quick-filter-btn" data-filter="upi">UPI Only</button>
        </div>
    `;
    
    // Insert before the results table
    const resultsTable = document.querySelector('.results');
    if (resultsTable) {
        resultsTable.parentNode.insertBefore(quickFilters, resultsTable);
    }
    
    // Add styles for quick filters
    const style = document.createElement('style');
    style.textContent = `
        .quick-filters {
            margin: 20px 0;
            padding: 15px;
            background: #f8f9fa;
            border-radius: 6px;
            border: 1px solid #dee2e6;
        }
        .quick-filter-buttons {
            display: flex;
            gap: 10px;
            flex-wrap: wrap;
        }
        .quick-filter-btn {
            background: #6c757d;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.2s ease;
        }
        .quick-filter-btn:hover {
            background: #545b62;
            transform: translateY(-1px);
        }
        .quick-filter-btn.active {
            background: #007bff;
        }
    `;
    document.head.appendChild(style);
    
    // Add click handlers
    const filterButtons = quickFilters.querySelectorAll('.quick-filter-btn');
    filterButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            const filter = this.dataset.filter;
            applyQuickFilter(filter);
            
            // Update active state
            filterButtons.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
        });
    });
}

function applyQuickFilter(filter) {
    const rows = document.querySelectorAll('#changelist-form tbody tr');
    
    rows.forEach(row => {
        const statusCell = row.querySelector('td:nth-child(6)'); // Status column
        const methodCell = row.querySelector('td:nth-child(5)'); // Payment method column
        
        if (statusCell && methodCell) {
            const status = statusCell.textContent.trim().toLowerCase();
            const method = methodCell.textContent.trim().toLowerCase();
            
            let show = true;
            
            switch (filter) {
                case 'pending_approval':
                    show = status === 'pending' && method === 'upi';
                    break;
                case 'approved':
                    show = status === 'approved';
                    break;
                case 'rejected':
                    show = status === 'rejected';
                    break;
                case 'upi':
                    show = method === 'upi';
                    break;
            }
            
            row.style.display = show ? '' : 'none';
        }
    });
}

function addKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Only activate when not in input fields
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
            return;
        }
        
        switch (e.key) {
            case 'a':
                if (e.ctrlKey || e.metaKey) {
                    e.preventDefault();
                    selectAllPayments();
                }
                break;
            case 'Escape':
                // Close any open modals
                const modal = document.querySelector('.screenshot-modal');
                if (modal) {
                    modal.remove();
                }
                break;
        }
    });
}

function selectAllPayments() {
    const checkboxes = document.querySelectorAll('input[name="_selected_action"]');
    const allChecked = Array.from(checkboxes).every(cb => cb.checked);
    
    checkboxes.forEach(checkbox => {
        checkbox.checked = !allChecked;
    });
}

// Add real-time status updates
function updatePaymentStatus(paymentId, newStatus) {
    const statusCell = document.querySelector(`tr[data-payment-id="${paymentId}"] td:nth-child(6)`);
    if (statusCell) {
        statusCell.innerHTML = `<span class="status-${newStatus}">${newStatus.charAt(0).toUpperCase() + newStatus.slice(1)}</span>`;
    }
}

// Add search functionality
function addSearchEnhancement() {
    const searchInput = document.querySelector('#searchbar');
    if (!searchInput) return;
    
    searchInput.addEventListener('input', function() {
        const searchTerm = this.value.toLowerCase();
        const rows = document.querySelectorAll('#changelist-form tbody tr');
        
        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(searchTerm) ? '' : 'none';
        });
    });
}

// Initialize search enhancement
document.addEventListener('DOMContentLoaded', addSearchEnhancement);

// Add export functionality
function addExportButtons() {
    const objectTools = document.querySelector('.object-tools');
    if (!objectTools) return;
    
    const exportBtn = document.createElement('a');
    exportBtn.href = '#';
    exportBtn.className = 'export-btn';
    exportBtn.textContent = 'Export to CSV';
    exportBtn.addEventListener('click', function(e) {
        e.preventDefault();
        exportToCSV();
    });
    
    objectTools.appendChild(exportBtn);
}

function exportToCSV() {
    const rows = document.querySelectorAll('#changelist-form tbody tr');
    let csv = 'Transaction ID,User,Payment Type,Amount,Payment Method,Status,Created At\n';
    
    rows.forEach(row => {
        const cells = row.querySelectorAll('td');
        if (cells.length >= 7) {
            const rowData = [
                cells[0].textContent.trim(), // Transaction ID
                cells[1].textContent.trim(), // User
                cells[2].textContent.trim(), // Payment Type
                cells[3].textContent.trim(), // Amount
                cells[4].textContent.trim(), // Payment Method
                cells[5].textContent.trim(), // Status
                cells[6].textContent.trim()  // Created At
            ];
            csv += rowData.map(field => `"${field}"`).join(',') + '\n';
        }
    });
    
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'payments_export.csv';
    a.click();
    window.URL.revokeObjectURL(url);
}

// Initialize export functionality
document.addEventListener('DOMContentLoaded', addExportButtons); 