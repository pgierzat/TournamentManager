/*!
    * Start Bootstrap - SB Admin v7.0.7 (https://startbootstrap.com/template/sb-admin)
    * Copyright 2013-2023 Start Bootstrap
    * Licensed under MIT (https://github.com/StartBootstrap/startbootstrap-sb-admin/blob/master/LICENSE)
    */
    //
// Scripts
//

// Apply sidebar state immediately before DOM is fully loaded
(function() {
    if (localStorage.getItem('sb|sidebar-toggle') === 'true') {
        document.body.classList.add('sb-sidenav-toggled');
    }
})();

window.addEventListener('DOMContentLoaded', event => {

    // Toggle the side navigation
    const sidebarToggle = document.body.querySelector('#sidebarToggle');
    if (sidebarToggle) {
        // Event listener for toggle button
        sidebarToggle.addEventListener('click', event => {
            event.preventDefault();
            document.body.classList.toggle('sb-sidenav-toggled');
            localStorage.setItem('sb|sidebar-toggle', document.body.classList.contains('sb-sidenav-toggled'));
        });
    }

    // Auto-dismiss alert messages after 5 seconds
    const autoCloseAlerts = () => {
        const alerts = document.querySelectorAll('.alert:not([data-no-auto-close="true"])');
        alerts.forEach(alert => {
            // Create a Bootstrap Alert instance
            const bsAlert = new bootstrap.Alert(alert);

            setTimeout(() => {
                // Use Bootstrap's close method which handles the animation
                if (alert && alert.parentNode) {
                    bsAlert.close();
                }
            }, 5000);
        });
    };

    // Run the auto-close function when DOM is loaded
    autoCloseAlerts();

    // Also handle dynamically added alerts with a MutationObserver
    const bodyElement = document.querySelector('body');
    const observer = new MutationObserver(mutations => {
        mutations.forEach(mutation => {
            if (mutation.addedNodes && mutation.addedNodes.length > 0) {
                // Check if any of the added nodes are alerts or contain alerts
                mutation.addedNodes.forEach(node => {
                    if (node.nodeType === 1) { // Element node
                        if (node.classList && node.classList.contains('alert') && !node.hasAttribute('data-no-auto-close')) {
                            // It's an alert
                            const bsAlert = new bootstrap.Alert(node);
                            setTimeout(() => {
                                if (node && node.parentNode) {
                                    bsAlert.close();
                                }
                            }, 5000);
                        } else {
                            // Check for alerts inside the node
                            const alerts = node.querySelectorAll('.alert:not([data-no-auto-close="true"])');
                            if (alerts.length > 0) {
                                alerts.forEach(alert => {
                                    const bsAlert = new bootstrap.Alert(alert);
                                    setTimeout(() => {
                                        if (alert && alert.parentNode) {
                                            bsAlert.close();
                                        }
                                    }, 5000);
                                });
                            }
                        }
                    }
                });
            }
        });
    });

    // Start observing the body for changes
    observer.observe(bodyElement, {
        childList: true,
        subtree: true
    });
});