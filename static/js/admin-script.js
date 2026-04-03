// Admin Dashboard JavaScript
document.addEventListener('DOMContentLoaded', function() {
    // Sidebar Toggle
    const sidebarCollapse = document.getElementById('sidebarCollapse');
    const sidebar = document.getElementById('sidebar');
    
    if (sidebarCollapse && sidebar) {
        sidebarCollapse.addEventListener('click', function() {
            sidebar.classList.toggle('collapsed');
            
            // Save sidebar state to localStorage
            const isCollapsed = sidebar.classList.contains('collapsed');
            localStorage.setItem('sidebarCollapsed', isCollapsed);
        });
        
        // Restore sidebar state from localStorage
        const sidebarState = localStorage.getItem('sidebarCollapsed');
        if (sidebarState === 'true') {
            sidebar.classList.add('collapsed');
        }
    }
    
    // Mobile sidebar toggle
    const mobileSidebarToggle = document.createElement('button');
    mobileSidebarToggle.className = 'btn btn-primary d-md-none position-fixed';
    mobileSidebarToggle.style.cssText = 'top: 20px; left: 20px; z-index: 1001; border-radius: 50%; width: 50px; height: 50px;';
    mobileSidebarToggle.innerHTML = '<i class="fas fa-bars"></i>';
    
    if (window.innerWidth < 768) {
        document.body.appendChild(mobileSidebarToggle);
        
        mobileSidebarToggle.addEventListener('click', function() {
            sidebar.classList.toggle('active');
        });
        
        // Close sidebar when clicking outside on mobile
        document.addEventListener('click', function(e) {
            if (window.innerWidth < 768 && 
                !sidebar.contains(e.target) && 
                !mobileSidebarToggle.contains(e.target)) {
                sidebar.classList.remove('active');
            }
        });
    }
    
    // Handle window resize
    window.addEventListener('resize', function() {
        if (window.innerWidth >= 768) {
            if (mobileSidebarToggle.parentNode) {
                mobileSidebarToggle.parentNode.removeChild(mobileSidebarToggle);
            }
            sidebar.classList.remove('active');
        } else {
            if (!mobileSidebarToggle.parentNode) {
                document.body.appendChild(mobileSidebarToggle);
            }
        }
    });
    
    // Active menu highlighting
    const currentPath = window.location.pathname;
    const menuLinks = document.querySelectorAll('.sidebar-menu a');
    
    menuLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.parentElement.classList.add('active');
        }
    });
    
    // Smooth scroll for internal links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Auto-refresh dashboard data every 30 seconds
    let autoRefreshInterval;
    
    function startAutoRefresh() {
        autoRefreshInterval = setInterval(function() {
            // Only refresh if we're on the dashboard page
            if (currentPath.includes('/admin/')) {
                refreshDashboardData();
            }
        }, 30000); // 30 seconds
    }
    
    function stopAutoRefresh() {
        if (autoRefreshInterval) {
            clearInterval(autoRefreshInterval);
        }
    }
    
    function refreshDashboardData() {
        // Add loading indicators
        const statCards = document.querySelectorAll('.stat-card');
        statCards.forEach(card => {
            card.style.opacity = '0.6';
        });
        
        // Simulate data refresh (replace with actual API call)
        setTimeout(function() {
            statCards.forEach(card => {
                card.style.opacity = '1';
            });
            
            // Update last refresh time
            updateLastRefreshTime();
        }, 1000);
    }
    
    function updateLastRefreshTime() {
        const now = new Date();
        const timeString = now.toLocaleTimeString();
        
        let refreshIndicator = document.getElementById('last-refresh');
        if (!refreshIndicator) {
            refreshIndicator = document.createElement('div');
            refreshIndicator.id = 'last-refresh';
            refreshIndicator.className = 'text-muted small text-end mb-3';
            refreshIndicator.style.cssText = 'position: fixed; bottom: 20px; right: 20px; z-index: 1000;';
            document.body.appendChild(refreshIndicator);
        }
        
        refreshIndicator.innerHTML = `<i class="fas fa-sync-alt me-1"></i>Last updated: ${timeString}`;
    }
    
    // Start auto-refresh if on dashboard
    if (currentPath.includes('/admin/')) {
        startAutoRefresh();
        updateLastRefreshTime();
    }
    
    // Cleanup on page unload
    window.addEventListener('beforeunload', function() {
        stopAutoRefresh();
    });
    
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
    
    // Handle form submissions with AJAX
    document.querySelectorAll('form[data-ajax="true"]').forEach(form => {
        form.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const submitBtn = form.querySelector('button[type="submit"]');
            const originalText = submitBtn.innerHTML;
            
            // Show loading state
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Loading...';
            
            // Simulate AJAX submission (replace with actual fetch)
            setTimeout(function() {
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalText;
                
                // Show success message
                showAlert('success', 'Operation completed successfully!');
            }, 1500);
        });
    });
    
    // Alert helper function
    function showAlert(type, message) {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(alertDiv);
        
        // Auto-remove after 5 seconds
        setTimeout(function() {
            if (alertDiv.parentNode) {
                alertDiv.parentNode.removeChild(alertDiv);
            }
        }, 5000);
    }
    
    // Print dashboard functionality
    const printBtn = document.querySelector('[data-action="print"]');
    if (printBtn) {
        printBtn.addEventListener('click', function() {
            window.print();
        });
    }
    
    // Export data functionality
    document.querySelectorAll('[data-export]').forEach(btn => {
        btn.addEventListener('click', function() {
            const format = this.dataset.export;
            showAlert('info', `Exporting data as ${format.toUpperCase()}...`);
            
            // Simulate export (replace with actual export logic)
            setTimeout(function() {
                showAlert('success', `Data exported successfully as ${format.toUpperCase()}!`);
            }, 2000);
        });
    });
    
    // Search functionality
    const searchInput = document.querySelector('#admin-search');
    if (searchInput) {
        let searchTimeout;
        
        searchInput.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            const query = this.value.trim();
            
            if (query.length < 2) {
                clearSearchResults();
                return;
            }
            
            searchTimeout = setTimeout(function() {
                performSearch(query);
            }, 300);
        });
    }
    
    function performSearch(query) {
        // Implement search logic here
        console.log('Searching for:', query);
    }
    
    function clearSearchResults() {
        // Clear search results
        console.log('Clearing search results');
    }
    
    // Keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + K for search
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            const searchInput = document.querySelector('#admin-search');
            if (searchInput) {
                searchInput.focus();
            }
        }
        
        // Escape to close mobile sidebar
        if (e.key === 'Escape' && window.innerWidth < 768) {
            sidebar.classList.remove('active');
        }
    });
});
