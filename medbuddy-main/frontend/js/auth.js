(function () {
    const AUTH_KEY = 'medbuddy_auth';
    if (sessionStorage.getItem(AUTH_KEY) !== 'true') {
        window.location.replace('login.html');
    }
    window.medbuddyLogout = function () {
        sessionStorage.removeItem(AUTH_KEY);
        sessionStorage.removeItem('medbuddy_data');
        window.location.replace('login.html');
    };
})();
