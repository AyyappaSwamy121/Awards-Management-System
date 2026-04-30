// Main JavaScript for Awards Ceremony Management System

document.addEventListener('DOMContentLoaded', function() {
    // Initialize all components
    initCountdownTimer();
    initFormValidation();
    initImageLazyLoading();
    initTooltips();
    initModals();
    initPaymentMethods();
    initFileUpload();
    initSearchFilters();
    initCharts();
});

// Countdown Timer
function initCountdownTimer() {
    const countdownElement = document.getElementById('countdown-timer');
    if (!countdownElement) return;
    
    const targetDate = new Date(countdownElement.dataset.targetDate);
    
    function updateCountdown() {
        const now = new Date().getTime();
        const distance = targetDate.getTime() - now;
        
        if (distance < 0) {
            countdownElement.innerHTML = '<div class="text-center"><h4>Event has started!</h4></div>';
            return;
        }
        
        const days = Math.floor(distance / (1000 * 60 * 60 * 24));
        const hours = Math.floor((distance % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
        const minutes = Math.floor((distance % (1000 * 60 * 60)) / (1000 * 60));
        const seconds = Math.floor((distance % (1000 * 60)) / 1000);
        
        document.getElementById('countdown-days').textContent = days.toString().padStart(2, '0');
        document.getElementById('countdown-hours').textContent = hours.toString().padStart(2, '0');
        document.getElementById('countdown-minutes').textContent = minutes.toString().padStart(2, '0');
        document.getElementById('countdown-seconds').textContent = seconds.toString().padStart(2, '0');
    }
    
    updateCountdown();
    setInterval(updateCountdown, 1000);
}

// Form Validation
function initFormValidation() {
    const forms = document.querySelectorAll('.needs-validation');
    
    forms.forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
    
    // Real-time validation
    const inputs = document.querySelectorAll('input, textarea, select');
    inputs.forEach(input => {
        input.addEventListener('blur', function() {
            validateField(this);
        });
        
        input.addEventListener('input', function() {
            if (this.classList.contains('is-invalid')) {
                validateField(this);
            }
        });
    });
}

function validateField(field) {
    const isValid = field.checkValidity();
    field.classList.toggle('is-valid', isValid);
    field.classList.toggle('is-invalid', !isValid);
    
    // Show/hide custom error messages
    const errorElement = field.parentNode.querySelector('.invalid-feedback');
    if (errorElement) {
        errorElement.style.display = isValid ? 'none' : 'block';
    }
}

// Image Lazy Loading
function initImageLazyLoading() {
    const images = document.querySelectorAll('img[data-src]');
    
    const imageObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const img = entry.target;
                img.src = img.dataset.src;
                img.classList.remove('lazy');
                imageObserver.unobserve(img);
            }
        });
    });
    
    images.forEach(img => imageObserver.observe(img));
}

// Initialize Bootstrap Tooltips
function initTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

// Initialize Modals
function initModals() {
    // Auto-show modals with data-auto-show attribute
    const autoShowModals = document.querySelectorAll('[data-auto-show="true"]');
    autoShowModals.forEach(modal => {
        const modalInstance = new bootstrap.Modal(modal);
        modalInstance.show();
    });
    
    // Confirmation modals
    const confirmButtons = document.querySelectorAll('[data-confirm]');
    confirmButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const message = this.dataset.confirm;
            if (confirm(message)) {
                if (this.href) {
                    window.location.href = this.href;
                } else if (this.form) {
                    this.form.submit();
                }
            }
        });
    });
}

// Payment Methods
function initPaymentMethods() {
    const paymentMethods = document.querySelectorAll('.payment-method');
    
    paymentMethods.forEach(method => {
        method.addEventListener('click', function() {
            // Remove selected class from all methods
            paymentMethods.forEach(m => m.classList.remove('selected'));
            
            // Add selected class to clicked method
            this.classList.add('selected');
            
            // Update radio button
            const radio = this.querySelector('input[type="radio"]');
            if (radio) {
                radio.checked = true;
            }
            
            // Show/hide payment forms
            const paymentType = radio ? radio.value : '';
            showPaymentForm(paymentType);
        });
    });
}

function showPaymentForm(paymentType) {
    const forms = document.querySelectorAll('.payment-form');
    forms.forEach(form => {
        form.style.display = form.dataset.paymentType === paymentType ? 'block' : 'none';
    });
}

// File Upload
function initFileUpload() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            const files = this.files;
            const preview = this.parentNode.querySelector('.file-preview');
            
            if (preview) {
                preview.innerHTML = '';
                
                Array.from(files).forEach(file => {
                    const fileItem = document.createElement('div');
                    fileItem.className = 'file-item d-flex align-items-center mb-2';
                    
                    const icon = getFileIcon(file.type);
                    const size = formatFileSize(file.size);
                    
                    fileItem.innerHTML = `
                        <i class="${icon} me-2"></i>
                        <span class="file-name me-auto">${file.name}</span>
                        <small class="text-muted">${size}</small>
                    `;
                    
                    preview.appendChild(fileItem);
                });
            }
            
            // Validate file size and type
            validateFiles(this);
        });
    });
}

function getFileIcon(mimeType) {
    if (mimeType.startsWith('image/')) return 'fas fa-image text-primary';
    if (mimeType.includes('pdf')) return 'fas fa-file-pdf text-danger';
    if (mimeType.includes('word')) return 'fas fa-file-word text-primary';
    if (mimeType.includes('excel')) return 'fas fa-file-excel text-success';
    return 'fas fa-file text-secondary';
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function validateFiles(input) {
    const files = input.files;
    const maxSize = 10 * 1024 * 1024; // 10MB
    const allowedTypes = ['image/jpeg', 'image/png', 'application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
    
    let isValid = true;
    let errorMessage = '';
    
    Array.from(files).forEach(file => {
        if (file.size > maxSize) {
            isValid = false;
            errorMessage = 'File size must be less than 10MB';
        }
        
        if (!allowedTypes.includes(file.type)) {
            isValid = false;
            errorMessage = 'Only PDF, DOC, DOCX, JPG, and PNG files are allowed';
        }
    });
    
    const errorElement = input.parentNode.querySelector('.file-error');
    if (errorElement) {
        errorElement.textContent = errorMessage;
        errorElement.style.display = isValid ? 'none' : 'block';
    }
    
    input.classList.toggle('is-valid', isValid);
    input.classList.toggle('is-invalid', !isValid);
}

// Search and Filters
function initSearchFilters() {
    const searchInput = document.getElementById('search-input');
    const filterForm = document.getElementById('filter-form');
    
    if (searchInput) {
        let searchTimeout;
        searchInput.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                if (filterForm) {
                    filterForm.submit();
                }
            }, 500);
        });
    }
    
    // Filter dropdowns
    const filterSelects = document.querySelectorAll('.filter-select');
    filterSelects.forEach(select => {
        select.addEventListener('change', function() {
            if (filterForm) {
                filterForm.submit();
            }
        });
    });
    
    // Clear filters
    const clearFiltersBtn = document.getElementById('clear-filters');
    if (clearFiltersBtn) {
        clearFiltersBtn.addEventListener('click', function() {
            const form = this.closest('form');
            if (form) {
                form.reset();
                form.submit();
            }
        });
    }
}

// Charts (using Chart.js if available)
function initCharts() {
    // Nominations by Status Chart
    const nominationsChart = document.getElementById('nominations-chart');
    if (nominationsChart && typeof Chart !== 'undefined') {
        const data = JSON.parse(nominationsChart.dataset.chartData || '{}');
        
        new Chart(nominationsChart, {
            type: 'doughnut',
            data: {
                labels: Object.keys(data),
                datasets: [{
                    data: Object.values(data),
                    backgroundColor: [
                        '#ffc107', // pending
                        '#198754', // approved
                        '#dc3545', // rejected
                        '#ffd700'  // winner
                    ]
                }]
            },
            options: {
                responsive: true,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }
    
    // Revenue Chart
    const revenueChart = document.getElementById('revenue-chart');
    if (revenueChart && typeof Chart !== 'undefined') {
        const data = JSON.parse(revenueChart.dataset.chartData || '[]');
        
        new Chart(revenueChart, {
            type: 'line',
            data: {
                labels: data.map(item => item.date),
                datasets: [{
                    label: 'Revenue',
                    data: data.map(item => item.amount),
                    borderColor: '#0d6efd',
                    backgroundColor: 'rgba(13, 110, 253, 0.1)',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return '$' + value.toLocaleString();
                            }
                        }
                    }
                }
            }
        });
    }
}

// Utility Functions
function showLoading() {
    const overlay = document.createElement('div');
    overlay.className = 'spinner-overlay';
    overlay.innerHTML = '<div class="spinner"></div>';
    overlay.id = 'loading-overlay';
    document.body.appendChild(overlay);
}

function hideLoading() {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        overlay.remove();
    }
}

function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

// AJAX Form Submission
function submitFormAjax(form, successCallback, errorCallback) {
    const formData = new FormData(form);
    
    showLoading();
    
    fetch(form.action, {
        method: form.method,
        body: formData,
        headers: {
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
        }
    })
    .then(response => response.json())
    .then(data => {
        hideLoading();
        if (data.success) {
            if (successCallback) successCallback(data);
            showNotification(data.message || 'Operation completed successfully', 'success');
        } else {
            if (errorCallback) errorCallback(data);
            showNotification(data.message || 'An error occurred', 'danger');
        }
    })
    .catch(error => {
        hideLoading();
        console.error('Error:', error);
        if (errorCallback) errorCallback(error);
        showNotification('An unexpected error occurred', 'danger');
    });
}

// Export functions for global use
window.AwardsSystem = {
    showLoading,
    hideLoading,
    showNotification,
    submitFormAjax,
    validateField
};

