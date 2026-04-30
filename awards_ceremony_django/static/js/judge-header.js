// Judge Header JavaScript Functionality
document.addEventListener('DOMContentLoaded', function() {
    // Initialize judge header functionality
    initJudgeHeader();
});

function initJudgeHeader() {
    const judgeHeader = document.querySelector('.judge-header');
    if (!judgeHeader) return;

    // Add loading animation to stats
    animateStats();
    
    // Add hover effects to quick action buttons
    enhanceQuickActions();
    
    // Add real-time clock for judge sessions
    // addSessionTimer(); // Removed session timer
}

function animateStats() {
    const statNumbers = document.querySelectorAll('.judge-stat-number');
    
    statNumbers.forEach(stat => {
        const finalValue = parseInt(stat.textContent.match(/\d+/)[0]);
        animateNumber(stat, 0, finalValue, 1000);
    });
}

function animateNumber(element, start, end, duration) {
    const startTime = performance.now();
    const originalText = element.innerHTML;
    
    function updateNumber(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        const current = Math.floor(start + (end - start) * progress);
        element.innerHTML = originalText.replace(/\d+/, current);
        
        if (progress < 1) {
            requestAnimationFrame(updateNumber);
        }
    }
    
    requestAnimationFrame(updateNumber);
}

function enhanceQuickActions() {
    const buttons = document.querySelectorAll('.judge-quick-actions .btn');
    
    buttons.forEach(button => {
        button.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px) scale(1.02)';
        });
        
        button.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
        
        button.addEventListener('click', function() {
            // Add click feedback
            this.style.transform = 'translateY(1px) scale(0.98)';
            setTimeout(() => {
                this.style.transform = 'translateY(0) scale(1)';
            }, 150);
        });
    });
}

// Session timer functions removed
// function addSessionTimer() { ... }
// function startSessionTimer() { ... }



// Add CSS for new elements (timer styles removed)
const additionalStyles = `
    
    .judge-quick-actions .btn {
        position: relative;
        overflow: hidden;
    }
    
    .judge-quick-actions .btn::before {
        content: '';
        position: absolute;
        top: 0;
        left: -100%;
        width: 100%;
        height: 100%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.2), transparent);
        transition: left 0.5s;
    }
    
    .judge-quick-actions .btn:hover::before {
        left: 100%;
    }
`;

// Inject additional styles
const styleSheet = document.createElement('style');
styleSheet.textContent = additionalStyles;
document.head.appendChild(styleSheet);

// Export functions for potential use in other scripts
window.JudgeHeader = {
    initJudgeHeader,
    animateStats,
    enhanceQuickActions
    // addSessionTimer, // Removed from exports
}; 