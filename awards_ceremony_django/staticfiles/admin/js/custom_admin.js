// Django Admin Complete Dark Theme JavaScript
// Enhanced interactions and visual feedback for dark theme

document.addEventListener('DOMContentLoaded', function() {
    
    // ===== ENHANCED BUTTON INTERACTIONS =====
    const buttons = document.querySelectorAll('.button, input[type="submit"], input[type="button"], .btn, .admin-action-btn');
    
    buttons.forEach(button => {
        // Add subtle hover effect for dark theme
        button.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-1px)';
            this.style.boxShadow = '0 2px 8px rgba(255, 255, 255, 0.1)';
        });
        
        button.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.boxShadow = 'none';
        });
        
        // Add click effect
        button.addEventListener('mousedown', function() {
            this.style.transform = 'translateY(1px)';
            this.style.boxShadow = '0 1px 3px rgba(255, 255, 255, 0.05)';
        });
        
        button.addEventListener('mouseup', function() {
            this.style.transform = 'translateY(-1px)';
            this.style.boxShadow = '0 2px 8px rgba(255, 255, 255, 0.1)';
        });
    });
    
    // ===== TABLE ROW HIGHLIGHTING FOR DARK THEME =====
    const tableRows = document.querySelectorAll('#result_list tbody tr');
    
    tableRows.forEach(row => {
        row.addEventListener('mouseenter', function() {
            this.style.backgroundColor = '#333333';
            this.style.transition = 'background-color 0.2s ease';
        });
        
        row.addEventListener('mouseleave', function() {
            // Reset to original background based on row position
            const isEven = Array.from(this.parentNode.children).indexOf(this) % 2 === 1;
            this.style.backgroundColor = isEven ? '#222222' : '#2a2a2a';
        });
    });
    
    // ===== FORM FIELD ENHANCEMENTS FOR DARK THEME =====
    const formFields = document.querySelectorAll('input[type="text"], input[type="password"], input[type="email"], input[type="number"], input[type="url"], input[type="tel"], textarea, select');
    
    formFields.forEach(field => {
        // Add focus animation for dark theme
        field.addEventListener('focus', function() {
            this.style.borderColor = '#ffffff';
            this.style.boxShadow = '0 0 0 2px rgba(255, 255, 255, 0.2)';
            this.style.transition = 'all 0.2s ease';
        });
        
        field.addEventListener('blur', function() {
            this.style.borderColor = '#555555';
            this.style.boxShadow = 'none';
        });
        
        // Add subtle hover effect for dark theme
        field.addEventListener('mouseenter', function() {
            if (this !== document.activeElement) {
                this.style.borderColor = '#777777';
            }
        });
        
        field.addEventListener('mouseleave', function() {
            if (this !== document.activeElement) {
                this.style.borderColor = '#555555';
            }
        });
    });
    
    // ===== PAGINATION ENHANCEMENTS FOR DARK THEME =====
    const paginationLinks = document.querySelectorAll('.paginator a');
    
    paginationLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-1px)';
            this.style.boxShadow = '0 2px 6px rgba(255, 255, 255, 0.1)';
            this.style.transition = 'all 0.2s ease';
        });
        
        link.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.boxShadow = 'none';
        });
    });
    
    // ===== OBJECT TOOLS ENHANCEMENTS FOR DARK THEME =====
    const objectToolsLinks = document.querySelectorAll('.object-tools a');
    
    objectToolsLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-1px)';
            this.style.boxShadow = '0 2px 6px rgba(255, 255, 255, 0.1)';
            this.style.transition = 'all 0.2s ease';
        });
        
        link.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
            this.style.boxShadow = 'none';
        });
    });
    
    // ===== FILTER ENHANCEMENTS FOR DARK THEME =====
    const filterLinks = document.querySelectorAll('#changelist-filter a');
    
    filterLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            this.style.color = '#cccccc';
            this.style.transition = 'color 0.2s ease';
        });
        
        link.addEventListener('mouseleave', function() {
            this.style.color = '#ffffff';
        });
    });
    
    // ===== MESSAGE ENHANCEMENTS FOR DARK THEME =====
    const messages = document.querySelectorAll('.messagelist li');
    
    messages.forEach(message => {
        // Add subtle entrance animation for dark theme
        message.style.opacity = '0';
        message.style.transform = 'translateY(-10px)';
        message.style.transition = 'all 0.3s ease';
        
        setTimeout(() => {
            message.style.opacity = '1';
            message.style.transform = 'translateY(0)';
        }, 100);
        
        // Add hover effect for dark theme
        message.addEventListener('mouseenter', function() {
            this.style.backgroundColor = '#333333';
            this.style.transform = 'translateX(5px)';
            this.style.transition = 'all 0.2s ease';
        });
        
        message.addEventListener('mouseleave', function() {
            this.style.backgroundColor = '#2a2a2a';
            this.style.transform = 'translateX(0)';
        });
    });
    
    // ===== MODULE ENHANCEMENTS FOR DARK THEME =====
    const modules = document.querySelectorAll('.module');
    
    modules.forEach(module => {
        // Add subtle shadow on hover for dark theme
        module.addEventListener('mouseenter', function() {
            this.style.boxShadow = '0 4px 12px rgba(255, 255, 255, 0.05)';
            this.style.transform = 'translateY(-2px)';
            this.style.transition = 'all 0.3s ease';
        });
        
        module.addEventListener('mouseleave', function() {
            this.style.boxShadow = 'none';
            this.style.transform = 'translateY(0)';
        });
    });
    
    // ===== CHECKBOX AND RADIO ENHANCEMENTS FOR DARK THEME =====
    const checkboxes = document.querySelectorAll('input[type="checkbox"], input[type="radio"]');
    
    checkboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            if (this.checked) {
                this.style.accentColor = '#ffffff';
            }
        });
        
        // Add hover effect for checkboxes
        checkbox.addEventListener('mouseenter', function() {
            this.style.borderColor = '#777777';
            this.style.transition = 'border-color 0.2s ease';
        });
        
        checkbox.addEventListener('mouseleave', function() {
            this.style.borderColor = '#555555';
        });
    });
    
    // ===== LOADING STATES FOR DARK THEME =====
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
        form.addEventListener('submit', function() {
            const submitButton = this.querySelector('input[type="submit"], .button.default');
            if (submitButton) {
                submitButton.style.opacity = '0.7';
                submitButton.style.cursor = 'wait';
                submitButton.value = 'Processing...';
            }
        });
    });
    
    // ===== ACCESSIBILITY ENHANCEMENTS FOR DARK THEME =====
    
    // Add keyboard navigation for buttons
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Tab') {
            const focusedElement = document.activeElement;
            if (focusedElement && (focusedElement.classList.contains('button') || 
                                  focusedElement.classList.contains('admin-action-btn') ||
                                  focusedElement.tagName === 'INPUT' && focusedElement.type === 'submit')) {
                focusedElement.style.outline = '2px solid #ffffff';
                focusedElement.style.outlineOffset = '2px';
            }
        }
    });
    
    // Remove outline when clicking
    document.addEventListener('mousedown', function(e) {
        if (e.target.classList.contains('button') || 
            e.target.classList.contains('admin-action-btn') ||
            (e.target.tagName === 'INPUT' && e.target.type === 'submit')) {
            e.target.style.outline = 'none';
        }
    });
    
    // ===== RESPONSIVE ENHANCEMENTS FOR DARK THEME =====
    function handleResponsive() {
        const isMobile = window.innerWidth <= 768;
        
        if (isMobile) {
            // Adjust button sizes for mobile
            const mobileButtons = document.querySelectorAll('.admin-action-btn');
            mobileButtons.forEach(button => {
                button.style.fontSize = '10px';
                button.style.padding = '4px 8px';
            });
            
            // Adjust table for mobile
            const tableCells = document.querySelectorAll('#result_list th, #result_list td');
            tableCells.forEach(cell => {
                cell.style.padding = '8px 4px';
                cell.style.fontSize = '12px';
            });
        }
    }
    
    // Handle responsive on load and resize
    handleResponsive();
    window.addEventListener('resize', handleResponsive);
    
    // ===== SMOOTH SCROLLING =====
    const internalLinks = document.querySelectorAll('a[href^="#"]');
    
    internalLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const targetId = this.getAttribute('href');
            const targetElement = document.querySelector(targetId);
            
            if (targetElement) {
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // ===== TOOLTIP ENHANCEMENTS FOR DARK THEME =====
    const elementsWithTitle = document.querySelectorAll('[title]');
    
    elementsWithTitle.forEach(element => {
        element.addEventListener('mouseenter', function() {
            const title = this.getAttribute('title');
            if (title) {
                const tooltip = document.createElement('div');
                tooltip.className = 'custom-tooltip';
                tooltip.textContent = title;
                tooltip.style.cssText = `
                    position: absolute;
                    background: #000000;
                    color: #ffffff;
                    padding: 8px 12px;
                    border-radius: 3px;
                    font-size: 12px;
                    z-index: 1000;
                    pointer-events: none;
                    opacity: 0;
                    transition: opacity 0.2s ease;
                    border: 1px solid #ffffff;
                `;
                
                document.body.appendChild(tooltip);
                
                const rect = this.getBoundingClientRect();
                tooltip.style.left = rect.left + (rect.width / 2) - (tooltip.offsetWidth / 2) + 'px';
                tooltip.style.top = rect.top - tooltip.offsetHeight - 5 + 'px';
                
                setTimeout(() => {
                    tooltip.style.opacity = '1';
                }, 10);
                
                this._tooltip = tooltip;
            }
        });
        
        element.addEventListener('mouseleave', function() {
            if (this._tooltip) {
                this._tooltip.remove();
                this._tooltip = null;
            }
        });
    });
    
    // ===== DARK THEME SPECIFIC ENHANCEMENTS =====
    
    // Enhance table link colors (usernames)
    const tableLinks = document.querySelectorAll('#result_list td a');
    tableLinks.forEach(link => {
        link.addEventListener('mouseenter', function() {
            this.style.color = '#cccccc';
            this.style.textDecoration = 'none';
            this.style.transition = 'color 0.2s ease';
        });
        
        link.addEventListener('mouseleave', function() {
            this.style.color = '#ffffff';
            this.style.textDecoration = 'underline';
        });
    });
    
    // Enhance filter panel interactions
    const filterItems = document.querySelectorAll('#changelist-filter li');
    filterItems.forEach(item => {
        item.addEventListener('mouseenter', function() {
            if (!this.classList.contains('selected')) {
                this.style.backgroundColor = '#333333';
                this.style.transition = 'background-color 0.2s ease';
            }
        });
        
        item.addEventListener('mouseleave', function() {
            if (!this.classList.contains('selected')) {
                this.style.backgroundColor = '#2a2a2a';
            }
        });
    });
    
    // Enhance search bar interactions
    const searchInput = document.querySelector('#searchbar input[type="text"]');
    if (searchInput) {
        searchInput.addEventListener('focus', function() {
            this.parentElement.style.borderColor = '#ffffff';
            this.parentElement.style.boxShadow = '0 0 0 2px rgba(255, 255, 255, 0.1)';
        });
        
        searchInput.addEventListener('blur', function() {
            this.parentElement.style.borderColor = '#444444';
            this.parentElement.style.boxShadow = 'none';
        });
    }
    
    // ===== PERFORMANCE OPTIMIZATIONS =====
    
    // Debounce resize events
    let resizeTimeout;
    window.addEventListener('resize', function() {
        clearTimeout(resizeTimeout);
        resizeTimeout = setTimeout(handleResponsive, 250);
    });
    
    // Use Intersection Observer for lazy loading effects
    if ('IntersectionObserver' in window) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                }
            });
        });
        
        // Observe modules for entrance animations
        modules.forEach(module => {
            module.style.opacity = '0';
            module.style.transform = 'translateY(20px)';
            module.style.transition = 'all 0.5s ease';
            observer.observe(module);
        });
    }
    
    // ===== DARK THEME COLOR UTILITIES =====
    
    // Function to apply dark theme colors dynamically
    function applyDarkThemeColors() {
        // Ensure all text is white
        const textElements = document.querySelectorAll('p, span, div, td, th, label');
        textElements.forEach(element => {
            if (getComputedStyle(element).color === 'rgb(0, 0, 0)' || 
                getComputedStyle(element).color === 'black') {
                element.style.color = '#ffffff';
            }
        });
        
        // Ensure all backgrounds are dark
        const backgroundElements = document.querySelectorAll('div, section, article');
        backgroundElements.forEach(element => {
            const bgColor = getComputedStyle(element).backgroundColor;
            if (bgColor === 'rgb(255, 255, 255)' || 
                bgColor === 'white' ||
                bgColor === 'rgb(248, 248, 248)') {
                element.style.backgroundColor = '#2a2a2a';
            }
        });
    }
    
    // Apply dark theme colors on page load
    setTimeout(applyDarkThemeColors, 100);
    
    console.log('Django Admin Complete Dark Theme JavaScript loaded successfully');
}); 