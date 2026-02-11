/* --- BDU Secure Election System - Unified Logic --- */

document.addEventListener('DOMContentLoaded', () => {
    console.log("BDU Election System Initialized...");

    // 1. Admin Registration Handler (Strict 6-Admin Logic)
    const adminRegForm = document.getElementById('admin-reg-form');
    if (adminRegForm) {
        adminRegForm.addEventListener('submit', function(e) {
            e.preventDefault();
            registerAdmin();
        });
    }

    // 2. Voting Confirmation
    const voteButtons = document.querySelectorAll('.btn-vote');
    voteButtons.forEach(btn => {
        btn.addEventListener('click', function(e) {
            const candidateName = this.getAttribute('data-name');
            if (!confirm(`Are you sure you want to cast your vote for ${candidateName}? This action cannot be undone.`)) {
                e.preventDefault();
            }
        });
    });

    // 3. Auto-Dismiss Alerts
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            setTimeout(() => alert.remove(), 500);
        }, 4000);
    });
});

/* --- ADMIN REGISTRATION API CALL --- */
async function registerAdmin() {
    // These IDs must match the 'id' attributes in your admin_registration.html
    const adminIdInput = document.getElementById('admin-id');
    const nameInput = document.getElementById('admin-name');
    const emailInput = document.getElementById('admin-email');
    const passwordInput = document.getElementById('admin-pw');
    const successDiv = document.getElementById('admin-success');
    const errorDiv = document.getElementById('admin-error');

    const payload = {
        admin_id: adminIdInput.value.trim().toUpperCase(),
        name: nameInput.value.trim(),
        email: emailInput.value.trim(),
        password: passwordInput.value
    };

    try {
        const response = await fetch('/api/register-admin', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (data.success) {
            successDiv.style.display = 'block';
            successDiv.innerText = data.message;
            errorDiv.style.display = 'none';
            // Redirect to login after 2 seconds
            setTimeout(() => {
                window.location.href = '/admin/login';
            }, 2000);
        } else {
            errorDiv.style.display = 'block';
            errorDiv.innerText = data.message;
            successDiv.style.display = 'none';
        }
    } catch (error) {
        console.error("Error:", error);
        errorDiv.style.display = 'block';
        errorDiv.innerText = "Connection failed. Please check the backend.";
    }
}

/* --- OTP / EMAIL VERIFICATION LOGIC --- */
function sendOTP() {
    const email = document.getElementById('email').value;
    if (!email) {
        alert("Please enter an email first.");
        return;
    }

    fetch('/api/send-otp', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert("Verification code sent to your BDU email!");
            document.getElementById('otp-section').style.display = 'block';
        } else {
            alert("Error: " + data.message);
        }
    });
}

/* --- FORM VALIDATION --- */
function validateRegistration() {
    const sid = document.getElementById('sid').value.trim().toUpperCase();
    const pw = document.getElementById('pw').value;
    
    // Check if user is trying to be an admin without authorization
    if (sid.startsWith("ADMIN")) {
        const allowed = ["ADMIN001", "ADMIN002", "ADMIN003", "ADMIN004", "ADMIN005", "ADMIN006"];
        if (!allowed.includes(sid)) {
            alert("Unauthorized Admin ID. Please use a valid Student ID.");
            return false;
        }
    }

    if (pw.length < 8) {
        alert("Password must be at least 8 characters long.");
        return false;
    }
    return true;
}