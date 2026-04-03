// Main JavaScript for Hospital Appointment System

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Form validation enhancements
    const forms = document.querySelectorAll('form');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });

    // Time slot selection for appointment booking
    const timeSlots = document.querySelectorAll('.time-slot');
    timeSlots.forEach(function(slot) {
        slot.addEventListener('click', function() {
            if (!this.classList.contains('unavailable')) {
                // Remove selected class from all slots
                timeSlots.forEach(function(s) {
                    s.classList.remove('selected');
                });
                
                // Add selected class to clicked slot
                this.classList.add('selected');
                
                // Update hidden input with selected time
                const startTimeInput = document.getElementById('id_start_time');
                const endTimeInput = document.getElementById('id_end_time');
                
                if (startTimeInput && endTimeInput) {
                    const times = this.textContent.split(' - ');
                    startTimeInput.value = times[0].trim();
                    endTimeInput.value = times[1].trim();
                }
            }
        });
    });

    // Doctor availability checker
    const doctorSelect = document.getElementById('id_doctor');
    const dateInput = document.getElementById('id_appointment_date');
    
    if (doctorSelect && dateInput) {
        function loadAvailableSlots() {
            const doctorId = doctorSelect.value;
            const date = dateInput.value;
            
            if (doctorId && date) {
                const url = `/appointments/api/available-slots/?doctor_id=${doctorId}&date=${date}`;
                
                fetch(url)
                    .then(response => response.json())
                    .then(data => {
                        if (data.slots) {
                            displayAvailableSlots(data.slots);
                        } else if (data.error) {
                            console.error('Error:', data.error);
                            showErrorMessage('Failed to load available slots');
                        }
                    })
                    .catch(error => {
                        console.error('Error:', error);
                        showErrorMessage('Failed to load available slots');
                    });
            }
        }
        
        doctorSelect.addEventListener('change', loadAvailableSlots);
        dateInput.addEventListener('change', loadAvailableSlots);
    }

    // Email availability checker
    const emailInput = document.getElementById('id_email');
    if (emailInput) {
        let timeout;
        
        emailInput.addEventListener('blur', function() {
            clearTimeout(timeout);
            const email = this.value;
            
            if (email) {
                timeout = setTimeout(function() {
                    checkEmailAvailability(email);
                }, 500);
            }
        });
    }

    // Password strength indicator
    const passwordInputs = document.querySelectorAll('input[type="password"]');
    passwordInputs.forEach(function(input) {
        if (input.id && input.id.includes('password1')) {
            input.addEventListener('input', function() {
                checkPasswordStrength(this.value);
            });
        }
    });

    // Smooth scroll for anchor links
    const anchorLinks = document.querySelectorAll('a[href^="#"]');
    anchorLinks.forEach(function(link) {
        link.addEventListener('click', function(e) {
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

    // Loading states for forms
    const submitButtons = document.querySelectorAll('button[type="submit"]');
    submitButtons.forEach(function(button) {
        const form = button.closest('form');
        if (form) {
            form.addEventListener('submit', function() {
                button.disabled = true;
                button.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Loading...';
                
                // Re-enable after 10 seconds in case of error
                setTimeout(function() {
                    button.disabled = false;
                    button.innerHTML = button.getAttribute('data-original-text') || 'Submit';
                }, 10000);
            });
        }
    });
});

// Helper functions

function displayAvailableSlots(slots) {
    const container = document.getElementById('available-slots-container');
    if (!container) return;
    
    container.innerHTML = '';
    
    if (slots.length === 0) {
        container.innerHTML = '<p class="text-muted">No available slots for this date.</p>';
        return;
    }
    
    const slotsHtml = slots.map(slot => 
        `<span class="time-slot">${slot.start_time} - ${slot.end_time}</span>`
    ).join('');
    
    container.innerHTML = `
        <h6>Available Time Slots:</h6>
        <div class="slots-container">
            ${slotsHtml}
        </div>
    `;
    
    // Re-attach click handlers to new slots
    const newTimeSlots = container.querySelectorAll('.time-slot');
    newTimeSlots.forEach(function(slot) {
        slot.addEventListener('click', function() {
            newTimeSlots.forEach(function(s) {
                s.classList.remove('selected');
            });
            this.classList.add('selected');
            
            const startTimeInput = document.getElementById('id_start_time');
            const endTimeInput = document.getElementById('id_end_time');
            
            if (startTimeInput && endTimeInput) {
                const times = this.textContent.split(' - ');
                startTimeInput.value = times[0].trim();
                endTimeInput.value = times[1].trim();
            }
        });
    });
}

function checkEmailAvailability(email) {
    const url = `/users/check-email/?email=${encodeURIComponent(email)}`;
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            const emailInput = document.getElementById('id_email');
            const feedback = emailInput.nextElementSibling;
            
            if (!data.available) {
                emailInput.classList.add('is-invalid');
                if (feedback && feedback.classList.contains('invalid-feedback')) {
                    feedback.textContent = 'This email is already registered.';
                } else {
                    const div = document.createElement('div');
                    div.className = 'invalid-feedback';
                    div.textContent = 'This email is already registered.';
                    emailInput.parentNode.appendChild(div);
                }
            } else {
                emailInput.classList.remove('is-invalid');
                const existingFeedback = emailInput.parentNode.querySelector('.invalid-feedback');
                if (existingFeedback) {
                    existingFeedback.remove();
                }
            }
        })
        .catch(error => {
            console.error('Error checking email:', error);
        });
}

function checkPasswordStrength(password) {
    const strengthIndicator = document.getElementById('password-strength');
    if (!strengthIndicator) return;
    
    let strength = 0;
    
    // Check length
    if (password.length >= 8) strength++;
    if (password.length >= 12) strength++;
    
    // Check for lowercase, uppercase, numbers, special characters
    if (/[a-z]/.test(password)) strength++;
    if (/[A-Z]/.test(password)) strength++;
    if (/[0-9]/.test(password)) strength++;
    if (/[^a-zA-Z0-9]/.test(password)) strength++;
    
    // Update indicator
    const strengthText = ['Very Weak', 'Weak', 'Fair', 'Good', 'Strong', 'Very Strong'][strength] || 'Very Weak';
    const strengthColor = ['#dc3545', '#dc3545', '#ffc107', '#28a745', '#28a745', '#28a745'][strength] || '#dc3545';
    
    strengthIndicator.textContent = strengthText;
    strengthIndicator.style.color = strengthColor;
}

function showErrorMessage(message) {
    const alertDiv = document.createElement('div');
    alertDiv.className = 'alert alert-danger alert-dismissible fade show';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-hide after 5 seconds
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alertDiv);
            bsAlert.close();
        }, 5000);
    }
}

function showSuccessMessage(message) {
    const alertDiv = document.createElement('div');
    alertDiv.className = 'alert alert-success alert-dismissible fade show';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-hide after 5 seconds
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alertDiv);
            bsAlert.close();
        }, 5000);
    }
}
