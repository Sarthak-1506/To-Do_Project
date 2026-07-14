document.addEventListener('DOMContentLoaded', function() {
    
    // ==========================================
    // 1. Dark Mode System
    // ==========================================
    const darkModeToggle = document.getElementById('dark-mode-toggle');
    const htmlElement = document.documentElement;
    const themeIcon = document.getElementById('theme-icon');

    // Retrieve saved theme or default to system theme
    const savedTheme = localStorage.getItem('theme');
    const systemPrefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    
    const applyTheme = (theme) => {
        if (theme === 'dark') {
            htmlElement.setAttribute('data-theme', 'dark');
            localStorage.setItem('theme', 'dark');
            if (themeIcon) {
                themeIcon.className = 'bi bi-sun-fill';
            }
        } else {
            htmlElement.removeAttribute('data-theme');
            localStorage.setItem('theme', 'light');
            if (themeIcon) {
                themeIcon.className = 'bi bi-moon-fill';
            }
        }
    };

    // Initialize theme
    if (savedTheme === 'dark' || (!savedTheme && systemPrefersDark)) {
        applyTheme('dark');
    } else {
        applyTheme('light');
    }

    if (darkModeToggle) {
        darkModeToggle.addEventListener('click', () => {
            const currentTheme = htmlElement.getAttribute('data-theme') || 'light';
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            applyTheme(newTheme);
        });
    }

    // ==========================================
    // 2. Character Counter
    // ==========================================
    const setupCharCounter = (inputId, counterId, maxLength) => {
        const input = document.getElementById(inputId);
        const counter = document.getElementById(counterId);
        
        if (input && counter) {
            // Set initial state
            counter.textContent = `${input.value.length} / ${maxLength}`;
            
            input.addEventListener('input', () => {
                const currentLength = input.value.length;
                counter.textContent = `${currentLength} / ${maxLength}`;
                
                if (currentLength >= maxLength) {
                    counter.classList.add('text-danger');
                } else {
                    counter.classList.remove('text-danger');
                }
            });
        }
    };

    // Initialize character counters for task fields
    setupCharCounter('id_title', 'title-counter', 100);
    setupCharCounter('id_description', 'description-counter', 500);

    // ==========================================
    // 3. Live Date and Form Validation
    // ==========================================
    const dueDateInput = document.getElementById('id_due_date');
    const submitBtn = document.getElementById('submit-task-btn');
    const dateFeedback = document.getElementById('date-feedback');
    const todoForm = document.getElementById('task-form');

    // Only run due date validation when creating new task, editing can keep past dates.
    // Check form dataset to differentiate Add and Edit (e.g. data-action="add")
    if (dueDateInput && dateFeedback && todoForm) {
        const actionType = todoForm.getAttribute('data-action');
        
        const validateDate = () => {
            if (!dueDateInput.value) return true;
            
            // Compare local date (without times)
            const selectedDate = new Date(dueDateInput.value + 'T00:00:00');
            const today = new Date();
            today.setHours(0, 0, 0, 0);
            
            if (actionType === 'add' && selectedDate < today) {
                dateFeedback.textContent = "Due date cannot be in the past.";
                dateFeedback.style.display = 'block';
                dueDateInput.classList.add('is-invalid');
                if (submitBtn) submitBtn.disabled = true;
                return false;
            } else {
                dateFeedback.style.display = 'none';
                dueDateInput.classList.remove('is-invalid');
                if (submitBtn) submitBtn.disabled = false;
                return true;
            }
        };

        dueDateInput.addEventListener('change', validateDate);
        
        // Prevent form submission if invalid
        todoForm.addEventListener('submit', function(e) {
            if (!validateDate()) {
                e.preventDefault();
            }
        });
    }

    // ==========================================
    // 4. Delete Confirmation
    // ==========================================
    const deleteButtons = document.querySelectorAll('.delete-confirm-btn');
    deleteButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            const taskTitle = this.getAttribute('data-task-title') || 'this task';
            const confirmed = confirm(`Are you sure you want to delete "${taskTitle}"? This action cannot be undone.`);
            if (!confirmed) {
                e.preventDefault();
            }
        });
    });

    // ==========================================
    // 5. Toast / Messages Auto-dismiss
    // ==========================================
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            // Check if bootstrap classes exist or close manually
            alert.classList.add('fade');
            setTimeout(() => {
                alert.style.display = 'none';
            }, 300);
        }, 5000); // Dismiss after 5 seconds
    });
});
