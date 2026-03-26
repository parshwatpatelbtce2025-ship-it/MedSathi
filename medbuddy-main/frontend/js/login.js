const VALID_USERS = [
    { username: 'admin',    password: 'medbuddy2026' },
    { username: 'medbuddy', password: 'udaan2026'    },
    { username: 'demo',     password: 'demo123'      },
];

const AUTH_KEY = 'medbuddy_auth';

if (sessionStorage.getItem(AUTH_KEY) === 'true') {
    window.location.href = 'index.html';
}

document.addEventListener('DOMContentLoaded', () => {
    const form     = document.getElementById('loginForm');
    const uInput   = document.getElementById('usernameInput');
    const pInput   = document.getElementById('passwordInput');
    const errBox   = document.getElementById('errorBox');
    const errText  = document.getElementById('errorText');
    const loginBtn = document.getElementById('loginBtn');
    const pwToggle = document.getElementById('passwordToggle');

    if (pwToggle) {
        pwToggle.addEventListener('click', () => {
            const isPw = pInput.type === 'password';
            pInput.type = isPw ? 'text' : 'password';
            pwToggle.querySelector('.eye-open').style.display  = isPw ? 'none' : '';
            pwToggle.querySelector('.eye-closed').style.display = isPw ? '' : 'none';
        });
    }

    [uInput, pInput].forEach(el => el?.addEventListener('input', () => errBox?.classList.remove('active')));

    form?.addEventListener('submit', (e) => {
        e.preventDefault();
        const username = uInput.value.trim().toLowerCase();
        const password = pInput.value;

        if (!username || !password) {
            errText.textContent = 'Please enter both username and password.';
            errBox.classList.add('active');
            return;
        }

        const match = VALID_USERS.find(u => u.username === username && u.password === password);

        if (match) {
            loginBtn.innerHTML = `<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg> Welcome!`;
            loginBtn.style.background = '#27ae60';
            loginBtn.disabled = true;
            setTimeout(() => {
                sessionStorage.setItem(AUTH_KEY, 'true');
                window.location.href = 'index.html';
            }, 600);
        } else {
            errText.textContent = 'Invalid username or password.';
            errBox.classList.add('active');
            pInput.value = '';
            pInput.focus();
            document.getElementById('loginCard')?.classList.add('shake');
            setTimeout(() => document.getElementById('loginCard')?.classList.remove('shake'), 500);
        }
    });

    uInput?.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); pInput?.focus(); } });
});
