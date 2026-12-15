/**
 * Panel: detalles de uso en todas las pantallas.
 * - Lista de autos: si cambiás un estado o la portada, avisa que falta guardar y deja el botón a mano.
 * - Formulario de autos: las fotos cargadas se muestran dentro de la sección "Fotos".
 * - Ficha de una consulta: al tocar "Responder" se tilda "contactado" (así guardar no la vuelve atrás).
 */
(() => {
    document.addEventListener('DOMContentLoaded', () => {
        const listForm = document.getElementById('changelist-form');
        const saveBtn = listForm && listForm.querySelector('input[name=_save]');
        if (saveBtn) {
            const note = document.createElement('span');
            note.className = 'ga-dirty-note';
            note.textContent = 'Tenés cambios sin guardar';
            saveBtn.insertAdjacentElement('beforebegin', note);
            listForm.addEventListener('change', (e) => {
                if (e.target.closest('#result_list')) document.body.classList.add('ga-dirty');
            });
        }

        const photos = document.querySelector('.ga-photos-fieldset');
        const loaded = document.getElementById('images-group');
        if (photos && loaded) photos.appendChild(loaded);

        const contacted = document.getElementById('id_is_contacted');
        document.querySelectorAll('.field-reply_button .ga-btn-wa').forEach((btn) => {
            btn.addEventListener('click', () => { if (contacted) contacted.checked = true; });
        });
    });
})();
