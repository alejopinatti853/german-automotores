/**
 * Panel: detalles de uso en todas las pantallas.
 * - Lista de autos: si cambiás un estado o la portada, se guarda solo (sin buscar el botón Guardar).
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
                if (!e.target.closest('#result_list')) return;
                document.body.classList.add('ga-dirty');
                // Un toque y listo: se guarda enseguida
                note.textContent = 'Guardando…';
                saveBtn.disabled = false;
                if (listForm.requestSubmit) listForm.requestSubmit(saveBtn); else saveBtn.click();
                listForm.querySelectorAll('#result_list select, #result_list input').forEach((el) => {
                    if (el !== e.target) el.style.pointerEvents = 'none';
                });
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
