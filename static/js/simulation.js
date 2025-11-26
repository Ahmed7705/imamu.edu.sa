// Initialize with template variables
document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('simulationForm');
    const submitBtn = document.getElementById('submitBtn');
    const answeredCount = document.getElementById('answered-count');
    const progressFill = document.getElementById('progress-fill');
    
    // Get total emails from data attribute
    const totalEmails = parseInt(document.body.getAttribute('data-total-emails') || '0', 10);
    
    // Validate required elements
    if (!form || !submitBtn || !answeredCount || !progressFill) {
        console.error('Required elements not found');
        return;
    }
    
    // Update progress
    function updateProgress() {
        const checkedInputs = document.querySelectorAll('input[type="radio"]:checked');
        const count = checkedInputs.length;
        const percentage = Math.round((count / totalEmails) * 100);
        
        answeredCount.textContent = count;
        progressFill.style.width = `${percentage}%`;
        
        // Update submit button state and style
        const isComplete = count === totalEmails;
        submitBtn.disabled = !isComplete;
        
        if (isComplete) {
            submitBtn.innerHTML = '<i class="fas fa-paper-plane" style="margin-right: 8px;"></i> Submit All Responses';
            submitBtn.classList.add('pulse');
            setTimeout(() => submitBtn.classList.remove('pulse'), 1000);
        } else {
            submitBtn.innerHTML = `<i class="fas fa-spinner fa-spin" style="margin-right: 8px;"></i> ${count}/${totalEmails} Completed`;
        }
    }
    
    // Add change event to all radio buttons
    document.querySelectorAll('input[type="radio"]').forEach(radio => {
        radio.addEventListener('change', function() {
            // Remove highlight from the email card
            const emailCard = this.closest('.email-card');
            if (emailCard) {
                emailCard.classList.remove('highlight');
            }
            updateProgress();
        });
    });
    
    // Form submission
    form.addEventListener('submit', function(e) {
        const checkedInputs = document.querySelectorAll('input[type="radio"]:checked');
        
        if (checkedInputs.length < totalEmails) {
            e.preventDefault();
            
            // Highlight unanswered questions
            document.querySelectorAll('.email-card').forEach(card => {
                const hasChecked = card.querySelector('input[type="radio"]:checked');
                if (!hasChecked) {
                    card.classList.add('highlight');
                    
                    // Scroll to first unanswered question
                    card.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
            });
            
            // Show error message
            alert(`Please answer all ${totalEmails} questions before submitting.`);
        }
    });
    
    // Initialize progress
    updateProgress();
});
