/**
 * Comparador: guarda hasta 3 unidades en el navegador (localStorage).
 */
(() => {
    const KEY = 'ga_compare';
    const MAX = 3;
    const bar = document.getElementById('compareBar');
    if (!bar) return;
    const page = document.querySelector('[data-compare-page]');

    const read = () => {
        try {
            const ids = JSON.parse(localStorage.getItem(KEY) || '[]');
            return Array.isArray(ids) ? ids.map(String).slice(0, MAX) : [];
        } catch (e) { return []; }
    };
    const write = (ids) => {
        try { localStorage.setItem(KEY, JSON.stringify(ids)); } catch (e) { /* modo privado */ }
    };

    // En la página del comparador, la URL manda
    if (page) write((page.dataset.ids || '').split(',').filter(Boolean));

    let msgTimer;
    const flash = (text) => {
        const msg = document.getElementById('compareMsg');
        msg.textContent = text;
        clearTimeout(msgTimer);
        msgTimer = setTimeout(() => { msg.textContent = ''; }, 3500);
    };

    function render() {
        const ids = read();
        document.querySelectorAll('[data-compare-id]').forEach((btn) => {
            const on = ids.includes(btn.dataset.compareId);
            btn.setAttribute('aria-pressed', on ? 'true' : 'false');
            btn.querySelector('i').className = on ? 'bi bi-check-lg' : 'bi bi-plus-lg';
            btn.querySelector('span').textContent = on ? 'Comparando' : 'Comparar';
        });
        const show = ids.length > 0 && !page;
        bar.hidden = !show;
        document.body.classList.toggle('has-compare', show);
        document.getElementById('compareCount').textContent = ids.length;
        const go = document.getElementById('compareGo');
        go.href = `${bar.dataset.url}?ids=${ids.join(',')}`;
        go.classList.toggle('disabled', ids.length < 2);
        go.setAttribute('aria-disabled', ids.length < 2 ? 'true' : 'false');
        go.textContent = ids.length < 2 ? 'Elegí otro más' : 'Comparar';
    }

    document.addEventListener('click', (e) => {
        const btn = e.target.closest('[data-compare-id]');
        if (!btn) return;
        e.preventDefault();
        let ids = read();
        const id = btn.dataset.compareId;
        if (ids.includes(id)) {
            ids = ids.filter((x) => x !== id);
        } else if (ids.length >= MAX) {
            flash('Máximo 3 autos. Quitá uno para sumar otro.');
            return;
        } else {
            ids.push(id);
        }
        write(ids);
        render();
    });

    document.getElementById('compareClear').addEventListener('click', () => { write([]); render(); });
    window.addEventListener('storage', (e) => { if (e.key === KEY) render(); });
    render();
})();
