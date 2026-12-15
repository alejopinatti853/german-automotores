/**
 * Admin de autos: achica las fotos antes de subirlas y muestra los montos con puntos.
 */
(() => {
    const MAX_SIDE = 1600;
    const QUALITY = 0.82;
    const LIMIT_BYTES = 4 * 1024 * 1024; // Vercel acepta ~4,5 MB por envío

    const fmtMoney = (v) => Number(v || 0).toLocaleString('es-AR', { maximumFractionDigits: 0 });
    const fmtMB = (b) => (b / 1024 / 1024).toLocaleString('es-AR', { maximumFractionDigits: 1 }) + ' MB';

    async function shrink(file) {
        if (!file.type.startsWith('image/') || file.type === 'image/gif') return file;
        const bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
        const scale = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
        const canvas = document.createElement('canvas');
        canvas.width = Math.round(bitmap.width * scale);
        canvas.height = Math.round(bitmap.height * scale);
        canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
        const blob = await new Promise((res) => canvas.toBlob(res, 'image/jpeg', QUALITY));
        if (!blob || blob.size >= file.size) return file;
        return new File([blob], file.name.replace(/\.[^.]+$/, '') + '.jpg', { type: 'image/jpeg' });
    }

    function setupPhotos(input) {
        const box = document.createElement('div');
        box.className = 'ga-upload-preview';
        input.insertAdjacentElement('afterend', box);
        const form = input.closest('form');
        let busy = false;

        input.addEventListener('change', async () => {
            const files = [...input.files];
            box.innerHTML = '';
            if (!files.length) return;
            busy = true;
            box.innerHTML = '<p class="ga-upload-status">Preparando fotos…</p>';
            const out = new DataTransfer();
            for (const f of files) {
                try { out.items.add(await shrink(f)); } catch (e) { out.items.add(f); }
            }
            input.files = out.files;
            busy = false;

            const total = [...out.files].reduce((s, f) => s + f.size, 0);
            box.innerHTML = '';
            const grid = document.createElement('div');
            grid.className = 'ga-upload-grid';
            [...out.files].forEach((f, i) => {
                const fig = document.createElement('figure');
                const img = document.createElement('img');
                img.src = URL.createObjectURL(f);
                img.alt = '';
                fig.appendChild(img);
                if (i === 0) {
                    const cap = document.createElement('figcaption');
                    cap.textContent = 'Primera';
                    fig.appendChild(cap);
                }
                grid.appendChild(fig);
            });
            box.appendChild(grid);
            const status = document.createElement('p');
            status.className = 'ga-upload-status';
            status.textContent = `${out.files.length} foto${out.files.length === 1 ? '' : 's'} listas · ${fmtMB(total)}`;
            if (total > LIMIT_BYTES) {
                status.classList.add('is-error');
                status.textContent += '. Son muchas para una sola vez: elegí menos, guardá y después subí el resto.';
            }
            box.appendChild(status);
        });

        form.addEventListener('submit', (e) => {
            const total = [...input.files].reduce((s, f) => s + f.size, 0);
            if (busy) { e.preventDefault(); alert('Esperá a que terminen de prepararse las fotos.'); }
            else if (total > LIMIT_BYTES) { e.preventDefault(); alert('Las fotos pesan demasiado para un solo guardado. Elegí menos fotos.'); }
        });
    }

    function setupMoney(input) {
        const hint = document.createElement('span');
        hint.className = 'ga-money-hint';
        input.insertAdjacentElement('afterend', hint);
        const isPrice = input.name === 'price';
        const currency = document.getElementById('id_currency');
        const symbol = () => (currency && currency.value === 'USD' ? 'US$ ' : '$ ');
        const update = () => {
            hint.textContent = input.value ? `${isPrice ? symbol() : ''}${fmtMoney(input.value)}${isPrice ? '' : ' km'}` : '';
        };
        input.addEventListener('input', update);
        if (isPrice && currency) currency.addEventListener('change', update);
        if (input.value) input.value = String(Math.round(Number(input.value)));
        update();
    }

    document.addEventListener('DOMContentLoaded', () => {
        document.querySelectorAll('input[data-ga-photos]').forEach(setupPhotos);
        document.querySelectorAll('input[data-ga-money]').forEach(setupMoney);
    });
})();
