function setupPasswordButtons() {
    for (const button of document.querySelectorAll('[data-password-toggle]')) {
        const field = document.getElementById(button.getAttribute('aria-controls'));
        if (!field) continue;

        button.hidden = false;
        button.addEventListener('click', () => {
            const showPassword = field.type === 'password';
            const action = showPassword ? 'Скрыть' : 'Показать';
            field.type = showPassword ? 'text' : 'password';
            button.textContent = action;
            button.setAttribute('aria-label', action + ' поле «' + button.dataset.fieldLabel + '»');
        });
    }
}

function setupPasswordConfirmation() {
    const message = document.querySelector('[data-password-match]');
    if (!message) return;

    const form = message.closest('form');
    const password = form.elements.password1;
    const confirmation = form.elements.password2;

    function checkPasswords() {
        if (!confirmation.value) {
            message.textContent = '';
            delete message.dataset.state;
            return;
        }

        const matches = password.value === confirmation.value;
        const text = matches ? 'Пароли совпадают.' : 'Пароли пока не совпадают.';
        if (message.textContent !== text) {
            message.textContent = text;
            message.dataset.state = matches ? 'match' : 'mismatch';
        }
    }

    password.addEventListener('input', checkPasswords);
    confirmation.addEventListener('input', checkPasswords);
    checkPasswords();
}

function setupSubmissionFilters() {
    const filters = document.querySelector('[data-submission-filters]');
    if (!filters) return;

    const search = document.getElementById('submission-search');
    const status = document.getElementById('submission-status-filter');
    const count = filters.querySelector('[data-submission-count]');
    const noResults = document.querySelector('[data-submission-no-results]');
    const rows = [...document.querySelectorAll('[data-submission-status]')].map((row) => ({
        element: row,
        status: row.dataset.submissionStatus,
        text: row.querySelector('.application-content').textContent.toLocaleLowerCase('ru'),
    }));

    function applyFilters() {
        const query = search.value.trim().toLocaleLowerCase('ru');
        let visibleCount = 0;
        for (const row of rows) {
            const visible = row.text.includes(query) && (!status.value || row.status === status.value);
            row.element.hidden = !visible;
            if (visible) visibleCount += 1;
        }
        count.textContent = 'Показано ' + visibleCount + ' из ' + rows.length;
        noResults.hidden = visibleCount !== 0;
    }

    filters.hidden = false;
    search.addEventListener('input', applyFilters);
    status.addEventListener('change', applyFilters);
    applyFilters();
}

setupPasswordButtons();
setupPasswordConfirmation();
setupSubmissionFilters();
