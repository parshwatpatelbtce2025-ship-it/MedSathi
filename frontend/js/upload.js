const loadingMessages = [
    'Reading your document...',
    'Extracting medicines...',
    'Simplifying medical terms...',
    'Generating your summary...',
    'Almost done...'
];

document.addEventListener('DOMContentLoaded', () => {
    const uploadForm     = document.getElementById('uploadForm');
    const dropZone       = document.getElementById('dropZone');
    const fileInput      = document.getElementById('fileInput');
    const fileInfo       = document.getElementById('fileInfo');
    const textInput      = document.getElementById('textInput');
    const loadingSpinner = document.getElementById('loadingSpinner');
    const loadingMsg     = document.getElementById('loadingMsg');
    const errorBox       = document.getElementById('errorBox');
    const errorText      = document.getElementById('errorText');
    const langBtns       = document.querySelectorAll('.lang-btn');

    let currentLanguage = 'english';
    let msgInterval = null;

    langBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            langBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            currentLanguage = btn.dataset.lang;
        });
    });

    if (dropZone && fileInput) {
        dropZone.addEventListener('click', () => fileInput.click());
        dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.classList.add('dragover'); });
        dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
        dropZone.addEventListener('drop', (e) => {
            e.preventDefault(); dropZone.classList.remove('dragover');
            if (e.dataTransfer.files.length) { fileInput.files = e.dataTransfer.files; updateFileInfo(); }
        });
        fileInput.addEventListener('change', updateFileInfo);
    }

    function updateFileInfo() {
        if (fileInput?.files.length > 0) {
            const f = fileInput.files[0];
            if (fileInfo) fileInfo.textContent = `Selected: ${f.name} (${(f.size/1024).toFixed(0)} KB)`;
            hideError();
        } else {
            if (fileInfo) fileInfo.textContent = '';
        }
    }

    if (textInput) {
        textInput.addEventListener('input', () => {
            textInput.classList.toggle('has-content', textInput.value.trim().length > 0);
        });
    }

    function showError(msg) { if (errorText) errorText.textContent = msg; if (errorBox) errorBox.classList.add('active'); }
    function hideError() { if (errorBox) errorBox.classList.remove('active'); }

    function cycleMessages() {
        let idx = 0;
        msgInterval = setInterval(() => {
            idx = (idx + 1) % loadingMessages.length;
            if (loadingMsg) loadingMsg.textContent = loadingMessages[idx];
        }, 2200);
    }

    if (uploadForm) {
        uploadForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            hideError();
            const file = fileInput?.files[0] || null;
            const text = textInput?.value.trim() || '';
            const age  = document.getElementById('ageInput')?.value || '';

            if (!file && !text) {
                showError('Please upload a file or paste prescription text.');
                return;
            }

            uploadForm.style.display = 'none';
            loadingSpinner.classList.add('active');
            if (loadingMsg) loadingMsg.textContent = loadingMessages[0];
            cycleMessages();

            const formData = new FormData();
            if (file) {
                formData.append('file', file);
            } else {
                const blob = new Blob([text], { type: 'text/plain' });
                formData.append('file', blob, 'paste.txt');
            }
            if (age) formData.append('age', age);
            formData.append('language', currentLanguage);

            try {
                const response = await fetch('http://localhost:8000/api/analyze', {
                    method: 'POST',
                    body: formData
                });
                if (!response.ok) {
                    const err = await response.json().catch(() => ({}));
                    throw new Error(err.detail || `Server error ${response.status}`);
                }
                const data = await response.json();
                clearInterval(msgInterval);
                sessionStorage.setItem('medbuddy_data', JSON.stringify(data));
                window.location.href = 'results.html';
            } catch (error) {
                clearInterval(msgInterval);
                loadingSpinner.classList.remove('active');
                uploadForm.style.display = 'block';
                showError(error.message || 'Something went wrong. Please try again.');
            }
        });
    }
});
