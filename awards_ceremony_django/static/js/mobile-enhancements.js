/**
 * Mobile Enhancements for Awards Ceremony Management System
 * Provides touch gestures, mobile-specific interactions, and performance optimizations
 */

(function() {
    'use strict';

    // Mobile detection
    const isMobile = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
    const isTouchDevice = 'ontouchstart' in window || navigator.maxTouchPoints > 0;

    // Mobile-specific configurations
    const MOBILE_CONFIG = {
        touchDelay: 300,
        swipeThreshold: 50,
        longPressDelay: 500,
        doubleTapDelay: 300
    };

    /**
     * Mobile Navigation Enhancements
     */
    class MobileNavigation {
        constructor() {
            this.navbar = document.querySelector('.navbar-custom');
            this.navbarToggler = document.querySelector('.navbar-toggler');
            this.navbarCollapse = document.querySelector('.navbar-collapse');
            this.init();
        }

        init() {
            if (!this.navbar) return;

            // Auto-hide navbar on scroll down, show on scroll up
            this.setupScrollBehavior();

            // Close mobile menu when clicking outside
            this.setupClickOutside();

            // Add swipe to close mobile menu
            this.setupSwipeToClose();

            // Enhance mobile menu animations
            this.setupMenuAnimations();
        }

        setupScrollBehavior() {
            let lastScrollTop = 0;
            const scrollThreshold = 10;

            window.addEventListener('scroll', () => {
                if (!isMobile) return;

                const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
                
                if (Math.abs(scrollTop - lastScrollTop) > scrollThreshold) {
                    if (scrollTop > lastScrollTop && scrollTop > 100) {
                        // Scrolling down
                        this.navbar.style.transform = 'translateY(-100%)';
                    } else {
                        // Scrolling up
                        this.navbar.style.transform = 'translateY(0)';
                    }
                    lastScrollTop = scrollTop;
                }
            });
        }

        setupClickOutside() {
            document.addEventListener('click', (e) => {
                if (!isMobile) return;

                const isClickInsideNavbar = this.navbar && this.navbar.contains(e.target);
                const isMenuOpen = this.navbarCollapse && this.navbarCollapse.classList.contains('show');

                if (isMenuOpen && !isClickInsideNavbar) {
                    this.closeMobileMenu();
                }
            });
        }

        setupSwipeToClose() {
            if (!this.navbarCollapse) return;

            let startX = 0;
            let startY = 0;

            this.navbarCollapse.addEventListener('touchstart', (e) => {
                startX = e.touches[0].clientX;
                startY = e.touches[0].clientY;
            });

            this.navbarCollapse.addEventListener('touchmove', (e) => {
                if (!this.navbarCollapse.classList.contains('show')) return;

                const currentX = e.touches[0].clientX;
                const currentY = e.touches[0].clientY;
                const diffX = startX - currentX;
                const diffY = startY - currentY;

                // Horizontal swipe to close
                if (Math.abs(diffX) > MOBILE_CONFIG.swipeThreshold && Math.abs(diffX) > Math.abs(diffY)) {
                    if (diffX > 0) { // Swipe left
                        this.closeMobileMenu();
                    }
                }
            });
        }

        setupMenuAnimations() {
            if (!this.navbarCollapse) return;

            this.navbarCollapse.addEventListener('show.bs.collapse', () => {
                this.navbarCollapse.style.transition = 'all 0.3s ease';
            });

            this.navbarCollapse.addEventListener('hidden.bs.collapse', () => {
                this.navbarCollapse.style.transition = 'all 0.3s ease';
            });
        }

        closeMobileMenu() {
            if (this.navbarToggler && this.navbarCollapse.classList.contains('show')) {
                this.navbarToggler.click();
            }
        }
    }

    /**
     * Touch Gesture Handler
     */
    class TouchGestures {
        constructor() {
            this.init();
        }

        init() {
            this.setupSwipeGestures();
            this.setupLongPress();
            this.setupDoubleTap();
            this.setupPullToRefresh();
        }

        setupSwipeGestures() {
            const swipeableElements = document.querySelectorAll('.swipeable, .card, .btn');

            swipeableElements.forEach(element => {
                let startX = 0;
                let startY = 0;
                let isSwiping = false;

                element.addEventListener('touchstart', (e) => {
                    startX = e.touches[0].clientX;
                    startY = e.touches[0].clientY;
                    isSwiping = false;
                });

                element.addEventListener('touchmove', (e) => {
                    if (!isSwiping) {
                        const currentX = e.touches[0].clientX;
                        const currentY = e.touches[0].clientY;
                        const diffX = Math.abs(currentX - startX);
                        const diffY = Math.abs(currentY - startY);

                        if (diffX > MOBILE_CONFIG.swipeThreshold || diffY > MOBILE_CONFIG.swipeThreshold) {
                            isSwiping = true;
                        }
                    }
                });

                element.addEventListener('touchend', (e) => {
                    if (!isSwiping) return;

                    const endX = e.changedTouches[0].clientX;
                    const endY = e.changedTouches[0].clientY;
                    const diffX = startX - endX;
                    const diffY = startY - endY;

                    if (Math.abs(diffX) > Math.abs(diffY)) {
                        // Horizontal swipe
                        if (diffX > MOBILE_CONFIG.swipeThreshold) {
                            this.handleSwipeLeft(element, e);
                        } else if (diffX < -MOBILE_CONFIG.swipeThreshold) {
                            this.handleSwipeRight(element, e);
                        }
                    } else {
                        // Vertical swipe
                        if (diffY > MOBILE_CONFIG.swipeThreshold) {
                            this.handleSwipeUp(element, e);
                        } else if (diffY < -MOBILE_CONFIG.swipeThreshold) {
                            this.handleSwipeDown(element, e);
                        }
                    }
                });
            });
        }

        handleSwipeLeft(element, event) {
            // Handle swipe left gesture
            const swipeEvent = new CustomEvent('swipeleft', {
                detail: { element, originalEvent: event }
            });
            element.dispatchEvent(swipeEvent);
        }

        handleSwipeRight(element, event) {
            // Handle swipe right gesture
            const swipeEvent = new CustomEvent('swiperight', {
                detail: { element, originalEvent: event }
            });
            element.dispatchEvent(swipeEvent);
        }

        handleSwipeUp(element, event) {
            // Handle swipe up gesture
            const swipeEvent = new CustomEvent('swipeup', {
                detail: { element, originalEvent: event }
            });
            element.dispatchEvent(swipeEvent);
        }

        handleSwipeDown(element, event) {
            // Handle swipe down gesture
            const swipeEvent = new CustomEvent('swipedown', {
                detail: { element, originalEvent: event }
            });
            element.dispatchEvent(swipeEvent);
        }

        setupLongPress() {
            const longPressElements = document.querySelectorAll('.btn, .card, .nav-link');
            let longPressTimer = null;

            longPressElements.forEach(element => {
                element.addEventListener('touchstart', (e) => {
                    longPressTimer = setTimeout(() => {
                        this.handleLongPress(element, e);
                    }, MOBILE_CONFIG.longPressDelay);
                });

                element.addEventListener('touchend', () => {
                    if (longPressTimer) {
                        clearTimeout(longPressTimer);
                        longPressTimer = null;
                    }
                });

                element.addEventListener('touchmove', () => {
                    if (longPressTimer) {
                        clearTimeout(longPressTimer);
                        longPressTimer = null;
                    }
                });
            });
        }

        handleLongPress(element, event) {
            // Handle long press gesture
            const longPressEvent = new CustomEvent('longpress', {
                detail: { element, originalEvent: event }
            });
            element.dispatchEvent(longPressEvent);
        }

        setupDoubleTap() {
            const doubleTapElements = document.querySelectorAll('.btn, .card');
            let lastTap = 0;

            doubleTapElements.forEach(element => {
                element.addEventListener('touchend', (e) => {
                    const currentTime = new Date().getTime();
                    const tapLength = currentTime - lastTap;

                    if (tapLength < MOBILE_CONFIG.doubleTapDelay && tapLength > 0) {
                        this.handleDoubleTap(element, e);
                    }
                    lastTap = currentTime;
                });
            });
        }

        handleDoubleTap(element, event) {
            // Handle double tap gesture
            const doubleTapEvent = new CustomEvent('doubletap', {
                detail: { element, originalEvent: event }
            });
            element.dispatchEvent(doubleTapEvent);
        }

        setupPullToRefresh() {
            let startY = 0;
            let pullDistance = 0;
            const pullThreshold = 100;

            document.addEventListener('touchstart', (e) => {
                if (window.scrollY === 0) {
                    startY = e.touches[0].clientY;
                }
            });

            document.addEventListener('touchmove', (e) => {
                if (window.scrollY === 0 && startY > 0) {
                    pullDistance = e.touches[0].clientY - startY;
                    
                    if (pullDistance > 0) {
                        e.preventDefault();
                        this.showPullToRefreshIndicator(pullDistance);
                    }
                }
            });

            document.addEventListener('touchend', () => {
                if (pullDistance > pullThreshold) {
                    this.handlePullToRefresh();
                }
                this.hidePullToRefreshIndicator();
                startY = 0;
                pullDistance = 0;
            });
        }

        showPullToRefreshIndicator(distance) {
            // Show pull to refresh indicator
            let indicator = document.getElementById('pull-to-refresh-indicator');
            if (!indicator) {
                indicator = document.createElement('div');
                indicator.id = 'pull-to-refresh-indicator';
                indicator.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Pull to refresh';
                indicator.style.cssText = `
                    position: fixed;
                    top: 0;
                    left: 0;
                    right: 0;
                    background: rgba(0, 123, 255, 0.9);
                    color: white;
                    text-align: center;
                    padding: 1rem;
                    z-index: 9999;
                    transform: translateY(-100%);
                    transition: transform 0.3s ease;
                `;
                document.body.appendChild(indicator);
            }
            
            const progress = Math.min(distance / 100, 1);
            indicator.style.transform = `translateY(${(progress - 1) * 100}%)`;
        }

        hidePullToRefreshIndicator() {
            const indicator = document.getElementById('pull-to-refresh-indicator');
            if (indicator) {
                indicator.style.transform = 'translateY(-100%)';
                setTimeout(() => {
                    if (indicator.parentNode) {
                        indicator.parentNode.removeChild(indicator);
                    }
                }, 300);
            }
        }

        handlePullToRefresh() {
            // Handle pull to refresh action
            window.location.reload();
        }
    }

    /**
     * Mobile Form Enhancements
     */
    class MobileFormEnhancements {
        constructor() {
            this.init();
        }

        init() {
            this.setupFormOptimizations();
            this.setupInputEnhancements();
            this.setupFileUploadEnhancements();
        }

        setupFormOptimizations() {
            // Prevent zoom on input focus (iOS)
            const inputs = document.querySelectorAll('input[type="text"], input[type="email"], input[type="password"], textarea');
            
            inputs.forEach(input => {
                input.addEventListener('focus', () => {
                    if (isMobile) {
                        input.style.fontSize = '16px';
                    }
                });

                input.addEventListener('blur', () => {
                    if (isMobile) {
                        input.style.fontSize = '';
                    }
                });
            });

            // Auto-hide keyboard on form submission
            const forms = document.querySelectorAll('form');
            forms.forEach(form => {
                form.addEventListener('submit', () => {
                    if (isMobile) {
                        document.activeElement.blur();
                    }
                });
            });
        }

        setupInputEnhancements() {
            // Enhanced input validation for mobile
            const inputs = document.querySelectorAll('.form-control, .form-select');
            
            inputs.forEach(input => {
                input.addEventListener('invalid', (e) => {
                    e.preventDefault();
                    this.showMobileValidationMessage(input);
                });

                input.addEventListener('input', () => {
                    this.hideMobileValidationMessage(input);
                });
            });
        }

        showMobileValidationMessage(input) {
            const message = input.validationMessage;
            if (!message) return;

            let tooltip = input.parentNode.querySelector('.mobile-validation-tooltip');
            if (!tooltip) {
                tooltip = document.createElement('div');
                tooltip.className = 'mobile-validation-tooltip';
                tooltip.style.cssText = `
                    position: absolute;
                    background: #dc3545;
                    color: white;
                    padding: 0.5rem;
                    border-radius: 4px;
                    font-size: 0.8rem;
                    z-index: 1000;
                    max-width: 200px;
                    word-wrap: break-word;
                `;
                input.parentNode.style.position = 'relative';
                input.parentNode.appendChild(tooltip);
            }
            
            tooltip.textContent = message;
            tooltip.style.top = `${input.offsetHeight + 5}px`;
            tooltip.style.left = '0';
        }

        hideMobileValidationMessage(input) {
            const tooltip = input.parentNode.querySelector('.mobile-validation-tooltip');
            if (tooltip) {
                tooltip.remove();
            }
        }

        setupFileUploadEnhancements() {
            const fileInputs = document.querySelectorAll('input[type="file"]');
            
            fileInputs.forEach(input => {
                input.addEventListener('change', (e) => {
                    this.handleFileUpload(e.target);
                });
            });
        }

        handleFileUpload(input) {
            const files = input.files;
            if (!files.length) return;

            // Show file preview for images
            Array.from(files).forEach(file => {
                if (file.type.startsWith('image/')) {
                    this.showImagePreview(file, input);
                }
            });

            // Show file size and type information
            this.showFileInfo(files, input);
        }

        showImagePreview(file, input) {
            const reader = new FileReader();
            reader.onload = (e) => {
                let preview = input.parentNode.querySelector('.mobile-file-preview');
                if (!preview) {
                    preview = document.createElement('div');
                    preview.className = 'mobile-file-preview';
                    preview.style.cssText = `
                        margin-top: 0.5rem;
                        text-align: center;
                    `;
                    input.parentNode.appendChild(preview);
                }
                
                preview.innerHTML = `
                    <img src="${e.target.result}" style="max-width: 100px; max-height: 100px; border-radius: 4px;">
                    <p style="margin-top: 0.25rem; font-size: 0.8rem; color: #6c757d;">${file.name}</p>
                `;
            };
            reader.readAsDataURL(file);
        }

        showFileInfo(files, input) {
            let info = input.parentNode.querySelector('.mobile-file-info');
            if (!info) {
                info = document.createElement('div');
                info.className = 'mobile-file-info';
                info.style.cssText = `
                    margin-top: 0.5rem;
                    font-size: 0.8rem;
                    color: #6c757d;
                `;
                input.parentNode.appendChild(info);
            }
            
            const totalSize = Array.from(files).reduce((sum, file) => sum + file.size, 0);
            const sizeInMB = (totalSize / (1024 * 1024)).toFixed(2);
            
            info.textContent = `${files.length} file(s) selected (${sizeInMB} MB)`;
        }
    }

    /**
     * Mobile Performance Optimizations
     */
    class MobilePerformance {
        constructor() {
            this.init();
        }

        init() {
            this.setupLazyLoading();
            this.setupImageOptimization();
            this.setupScrollOptimization();
        }

        setupLazyLoading() {
            // Lazy load images
            const images = document.querySelectorAll('img[data-src]');
            
            if ('IntersectionObserver' in window) {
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
            } else {
                // Fallback for older browsers
                images.forEach(img => {
                    img.src = img.dataset.src;
                    img.classList.remove('lazy');
                });
            }
        }

        setupImageOptimization() {
            // Optimize images for mobile
            const images = document.querySelectorAll('img');
            
            images.forEach(img => {
                if (isMobile) {
                    img.style.maxWidth = '100%';
                    img.style.height = 'auto';
                }
            });
        }

        setupScrollOptimization() {
            // Optimize scroll performance
            let ticking = false;
            
            function updateScroll() {
                // Handle scroll-based animations
                ticking = false;
            }
            
            function requestTick() {
                if (!ticking) {
                    requestAnimationFrame(updateScroll);
                    ticking = true;
                }
            }
            
            window.addEventListener('scroll', requestTick);
        }
    }

    /**
     * Mobile Accessibility Enhancements
     */
    class MobileAccessibility {
        constructor() {
            this.init();
        }

        init() {
            this.setupFocusManagement();
            this.setupScreenReaderSupport();
            this.setupHighContrastSupport();
        }

        setupFocusManagement() {
            // Improve focus management for mobile
            const focusableElements = document.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
            
            focusableElements.forEach(element => {
                element.addEventListener('focus', () => {
                    if (isMobile) {
                        // Ensure focused element is visible
                        setTimeout(() => {
                            element.scrollIntoView({ behavior: 'smooth', block: 'center' });
                        }, 100);
                    }
                });
            });
        }

        setupScreenReaderSupport() {
            // Add ARIA labels for mobile
            const buttons = document.querySelectorAll('.btn:not([aria-label])');
            
            buttons.forEach(button => {
                if (button.textContent.trim()) {
                    button.setAttribute('aria-label', button.textContent.trim());
                }
            });
        }

        setupHighContrastSupport() {
            // Support for high contrast mode
            if (window.matchMedia && window.matchMedia('(prefers-contrast: high)').matches) {
                document.body.classList.add('high-contrast');
            }
        }
    }

    /**
     * Initialize all mobile enhancements
     */
    function initMobileEnhancements() {
        if (isMobile || isTouchDevice) {
            new MobileNavigation();
            new TouchGestures();
            new MobileFormEnhancements();
            new MobilePerformance();
            new MobileAccessibility();
        }
    }

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initMobileEnhancements);
    } else {
        initMobileEnhancements();
    }

    // Export for global access
    window.MobileEnhancements = {
        MobileNavigation,
        TouchGestures,
        MobileFormEnhancements,
        MobilePerformance,
        MobileAccessibility,
        isMobile,
        isTouchDevice
    };

})(); 