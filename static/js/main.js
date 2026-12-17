/**
 * Germán Automotores: interacción del sitio (sin dependencias).
 * Menú, panel de filtros, galería, apariciones al bajar, avisos y formularios a WhatsApp.
 */
(() => {
    const root = document.documentElement;
    root.classList.add('js');
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    /* Encabezado: línea inferior al bajar */
    const header = document.getElementById('siteHeader');
    const onScroll = () => header && header.classList.toggle('is-scrolled', window.scrollY > 4);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });

    /* Menú en celular */
    const menuBtn = document.getElementById('menuBtn');
    if (menuBtn) {
        const setMenu = (open) => {
            if (open && header) root.style.setProperty('--menu-top', `${header.getBoundingClientRect().bottom}px`);
            document.body.classList.toggle('menu-open', open);
            menuBtn.setAttribute('aria-expanded', String(open));
            menuBtn.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
        };
        menuBtn.addEventListener('click', () => setMenu(!document.body.classList.contains('menu-open')));
        document.addEventListener('keydown', (e) => { if (e.key === 'Escape') setMenu(false); });
        window.matchMedia('(min-width: 861px)').addEventListener('change', () => setMenu(false));
    }

    /* Panel lateral (filtros) */
    const openDrawer = (drawer) => {
        requestAnimationFrame(() => drawer.classList.add('is-open'));
        document.body.classList.add('drawer-open');
        drawer.querySelector('[data-drawer-close]')?.focus();
    };
    const closeDrawer = (drawer) => {
        drawer.classList.remove('is-open');
        document.body.classList.remove('drawer-open');
    };
    document.querySelectorAll('[data-drawer-open]').forEach((btn) => {
        const drawer = document.getElementById(btn.dataset.drawerOpen);
        if (!drawer) return;
        btn.addEventListener('click', () => openDrawer(drawer));
        drawer.querySelectorAll('[data-drawer-close]').forEach((el) => el.addEventListener('click', () => {
            closeDrawer(drawer);
            btn.focus();
        }));
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && drawer.classList.contains('is-open')) { closeDrawer(drawer); btn.focus(); }
        });
    });

    /* Orden del catálogo */
    document.querySelectorAll('[data-sort]').forEach((select) => {
        select.addEventListener('change', () => {
            const url = new URL(window.location.href);
            url.searchParams.set('order', select.value);
            url.searchParams.delete('page');
            window.location.href = url.toString();
        });
    });

    /* Fotos: aparecen suave cuando terminan de cargar (el recuadro gris ya ocupa su lugar, nada salta) */
    document.querySelectorAll('.car-media img, .showcase-item img, .gallery-track img, .promo-card img, .photo img').forEach((img) => {
        if (img.complete) return;
        img.classList.add('is-loading');
        const done = () => img.classList.remove('is-loading');
        img.addEventListener('load', done, { once: true });
        img.addEventListener('error', done, { once: true });
    });

    /* Aparición al bajar */
    const revealables = document.querySelectorAll('.reveal');
    // En las grillas, cada columna entra un poco después que la anterior
    document.querySelectorAll('.grid-cars').forEach((grid) => {
        const cols = getComputedStyle(grid).gridTemplateColumns.split(' ').length || 1;
        [...grid.children].forEach((card, i) => card.style.setProperty('--d', `${(i % cols) * 0.07}s`));
    });
    if (revealables.length && 'IntersectionObserver' in window && !reduceMotion) {
        const io = new IntersectionObserver((entries) => {
            entries.forEach((entry) => {
                if (entry.isIntersecting) { entry.target.classList.add('is-in'); io.unobserve(entry.target); }
            });
        }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
        revealables.forEach((el) => io.observe(el));
    } else {
        revealables.forEach((el) => el.classList.add('is-in'));
    }

    /* Galería de la ficha: deslizar con el dedo, flechas, miniaturas y teclado */
    /* Fotos de cada tarjeta: se pasan con el dedo o con las flechas, sin entrar a la ficha */
    document.querySelectorAll('[data-card-gallery]').forEach((media) => {
        const track = media.querySelector('.car-track');
        const dots = [...media.querySelectorAll('.car-dots i')];
        const prev = media.querySelector('[data-card-prev]');
        const next = media.querySelector('[data-card-next]');
        const total = dots.length;
        let index = 0;
        let frame = 0;

        const paint = () => {
            dots.forEach((dot, i) => dot.classList.toggle('is-active', i === index));
            prev.disabled = index === 0;
            next.disabled = index === total - 1;
        };
        const goTo = (i) => {
            const target = Math.max(0, Math.min(total - 1, i));
            track.scrollTo({ left: target * track.clientWidth, behavior: reduceMotion ? 'auto' : 'smooth' });
        };
        track.addEventListener('scroll', () => {
            cancelAnimationFrame(frame);
            frame = requestAnimationFrame(() => {
                const i = Math.round(track.scrollLeft / Math.max(1, track.clientWidth));
                if (i !== index) { index = i; paint(); }
            });
        }, { passive: true });
        prev.addEventListener('click', () => goTo(index - 1));
        next.addEventListener('click', () => goTo(index + 1));
        paint();
    });

    /* Fila de stock de la portada (celular): barra de avance y flechas, para que se note que se desliza */
    {
        const row = document.querySelector('[data-stock-row]');
        const ctrl = document.querySelector('[data-stock-ctrl]');
        if (row && ctrl) {
            const bar = ctrl.querySelector('[data-stock-bar]');
            const prev = ctrl.querySelector('[data-stock-prev]');
            const next = ctrl.querySelector('[data-stock-next]');
            const step = () => (row.firstElementChild ? row.firstElementChild.getBoundingClientRect().width + 12 : row.clientWidth);
            const paint = () => {
                const max = row.scrollWidth - row.clientWidth;
                if (max <= 0) return;
                bar.style.width = Math.min(100, ((row.scrollLeft + row.clientWidth) / row.scrollWidth) * 100) + '%';
                prev.disabled = row.scrollLeft < 4;
                next.disabled = row.scrollLeft > max - 4;
            };
            prev.addEventListener('click', () => row.scrollBy({ left: -step(), behavior: reduceMotion ? 'auto' : 'smooth' }));
            next.addEventListener('click', () => row.scrollBy({ left: step(), behavior: reduceMotion ? 'auto' : 'smooth' }));
            row.addEventListener('scroll', () => requestAnimationFrame(paint), { passive: true });
            window.addEventListener('resize', paint);
            paint();
        }
    }

    const gallery = document.querySelector('[data-gallery]');
    if (gallery) {
        const track = gallery.querySelector('.gallery-track');
        const slides = [...track.children];
        const counter = gallery.querySelector('[data-gallery-current]');
        const thumbs = [...document.querySelectorAll('[data-gallery-thumb]')];
        let current = 0;

        const goTo = (i) => {
            const index = (i + slides.length) % slides.length;
            track.scrollTo({ left: slides[index].offsetLeft, behavior: reduceMotion ? 'auto' : 'smooth' });
        };
        const sync = () => {
            const index = Math.round(track.scrollLeft / track.clientWidth);
            if (index === current) return;
            current = index;
            if (counter) counter.textContent = index + 1;
            thumbs.forEach((t, n) => t.classList.toggle('is-active', n === index));
            thumbs[index]?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
        };
        let ticking = false;
        track.addEventListener('scroll', () => {
            if (ticking) return;
            ticking = true;
            requestAnimationFrame(() => { sync(); ticking = false; });
        }, { passive: true });
        gallery.querySelector('.gallery-prev')?.addEventListener('click', () => goTo(current - 1));
        gallery.querySelector('.gallery-next')?.addEventListener('click', () => goTo(current + 1));
        thumbs.forEach((t, n) => t.addEventListener('click', () => goTo(n)));
        track.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowRight') { e.preventDefault(); goTo(current + 1); }
            if (e.key === 'ArrowLeft') { e.preventDefault(); goTo(current - 1); }
        });
    }

    /* Barra de compra en celular: aparece cuando el precio sale de la pantalla */
    const mobileBuy = document.querySelector('.mobile-buy');
    const priceAnchor = document.querySelector('[data-price-anchor]');
    if (mobileBuy && priceAnchor && 'IntersectionObserver' in window) {
        new IntersectionObserver(([entry]) => {
            mobileBuy.classList.toggle('is-visible', !entry.isIntersecting && entry.boundingClientRect.top < 0);
        }).observe(priceAnchor);
    } else if (mobileBuy) {
        mobileBuy.classList.add('is-visible');
    }

    /* Avisos: se cierran solos */
    document.querySelectorAll('.toast').forEach((toast) => {
        const close = () => { toast.classList.add('is-out'); setTimeout(() => toast.remove(), 300); };
        toast.querySelector('.toast-close')?.addEventListener('click', close);
        setTimeout(close, 6000);
    });

    /* Cotización de usado: arma el mensaje y abre WhatsApp */
    document.querySelectorAll('[data-tradein]').forEach((form) => {
        form.addEventListener('submit', (e) => {
            e.preventDefault();
            const km = Number(form.km.value).toLocaleString('es-AR');
            const value = (name) => (form.elements[name] ? form.elements[name].value.trim() : '');
            const car = [value('modelo'), value('version')].filter(Boolean).join(' ');
            const lines = [`Hola ${form.dataset.name}, quiero cotizar mi usado: ${car}, año ${value('anio')}, ${km} km.`];
            if (value('estado')) lines.push(`Estado: ${value('estado')}.`);
            if (value('plan')) lines.push(`Quiero: ${value('plan').toLowerCase()}.`);
            if (value('unidad')) lines.push(`Me interesa: ${value('unidad')}.`);
            if (value('comentario')) lines.push(value('comentario'));
            const msg = lines.join('\n');
            window.open(`https://wa.me/${form.dataset.tradein}?text=${encodeURIComponent(msg)}`, '_blank', 'noopener');
        });
    });
    /* --- Carrusel de portada: la foto nueva entra como cortina. La línea del auto actual se llena
       en 6 s y al terminar pasa al siguiente; se frena con el mouse encima, el foco adentro o al tocarlo. --- */
    document.querySelectorAll('[data-hero-carousel]').forEach((root) => {
        const slides = Array.from(root.querySelectorAll('.hero-photo'));
        const steps = Array.from(root.querySelectorAll('[data-hero-go]'));
        if (slides.length < 2) return;
        const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        let index = 0;

        const sync = () => {
            slides.forEach((s, i) => {
                const on = i === index;
                s.setAttribute('aria-hidden', on ? 'false' : 'true');
                if (on) s.removeAttribute('tabindex'); else s.setAttribute('tabindex', '-1');
            });
            steps.forEach((b, i) => b.setAttribute('aria-current', i === index ? 'true' : 'false'));
        };

        const go = (next, dir) => {
            next = (next + slides.length) % slides.length;
            if (next === index) return;
            const prev = slides[index];
            const cur = slides[next];
            slides.forEach((s) => s.classList.remove('is-leaving', 'is-entering', 'from-prev'));
            prev.classList.remove('is-active');
            prev.classList.add('is-leaving');
            cur.classList.add('is-active', 'is-entering');
            if (dir < 0) cur.classList.add('from-prev');
            index = next;
            sync();
            const done = () => { prev.classList.remove('is-leaving'); cur.classList.remove('is-entering', 'from-prev'); };
            if (reduce) done(); else setTimeout(done, 700);  // dura lo que la cortina (0,5 s) y el texto (0,65 s)
        };

        // El avance automático lo marca la animación de la línea (así se pausa junto con ella)
        const pauseBtn = root.querySelector('[data-hero-pause]');
        let stopped = false;   // pausado a mano con el botón
        if (!reduce) {
            root.classList.add('is-auto');
            pauseBtn.hidden = false;
            pauseBtn.addEventListener('click', () => {
                stopped = !stopped;
                touched = false;   // el botón manda: reanudar también vale después de haber deslizado
                pauseBtn.setAttribute('aria-label', stopped ? 'Reanudar el carrusel' : 'Pausar el carrusel');
                pauseBtn.querySelector('i').className = stopped ? 'bi bi-play-fill' : 'bi bi-pause-fill';
                setPaused();
            });
            root.querySelector('.hero-steps').addEventListener('animationend', (e) => {
                if (e.animationName === 'hero-fill') go(index + 1, 1);
            });
        }

        steps.forEach((b, i) => b.addEventListener('click', () => go(i, i < index ? -1 : 1)));
        root.querySelector('[data-hero-prev]').addEventListener('click', () => go(index - 1, -1));
        root.querySelector('[data-hero-next]').addEventListener('click', () => go(index + 1, 1));

        let touched = false;
        let focused = false;
        function setPaused() {
            root.classList.toggle('is-paused', stopped || touched || focused || document.hidden);
        }
        // Sin pausa al pasar el mouse: en la compu la portada ocupa casi toda la pantalla y parecía trabada.
        // Para frenarla está el botón de pausa.
        root.addEventListener('focusin', (e) => { focused = e.target.matches(':focus-visible'); setPaused(); });  // solo con teclado; tocar una flecha no la deja frenada
        root.addEventListener('focusout', (e) => { if (!root.contains(e.relatedTarget)) { focused = false; setPaused(); } });
        document.addEventListener('visibilitychange', setPaused);

        // Deslizar con el dedo o arrastrar con el mouse
        const track = root.querySelector('[data-hero-track]');
        let x0 = null;
        let swiped = false;
        track.addEventListener('pointerdown', (e) => { x0 = e.clientX; swiped = false; });
        track.addEventListener('pointerup', (e) => {
            if (x0 === null) return;
            const dx = e.clientX - x0;
            x0 = null;
            if (Math.abs(dx) > 40) {
                swiped = true;
                if (e.pointerType === 'touch') { touched = true; setPaused(); }
                go(index + (dx < 0 ? 1 : -1), dx < 0 ? 1 : -1);
            }
        });
        track.addEventListener('pointercancel', () => { x0 = null; });
        track.addEventListener('click', (e) => { if (swiped) { e.preventDefault(); swiped = false; } }, true);
        track.addEventListener('dragstart', (e) => e.preventDefault());
        sync();
    });

    /* --- Aparición suave al bajar: solo lo que está fuera de pantalla al cargar, así nada parpadea --- */
    if (!reduceMotion) {
        let pending = [];
        document.querySelectorAll('[data-reveal]').forEach((el) => pending.push([el, 0]));
        document.querySelectorAll('[data-reveal-group]').forEach((group) => {
            Array.from(group.children).forEach((el, i) => pending.push([el, (i % 4) * 70]));
        });
        pending = pending.filter(([el, delay]) => {
            if (el.getBoundingClientRect().top < window.innerHeight) return false;
            el.classList.add('reveal-pending');
            if (delay) el.style.transitionDelay = delay + 'ms';
            return true;
        });
        const check = () => {
            const limit = window.innerHeight * 0.94;
            pending = pending.filter(([el]) => {
                if (el.getBoundingClientRect().top > limit) return true;
                el.classList.add('is-revealed');
                return false;
            });
            if (!pending.length) window.removeEventListener('scroll', check);
        };
        if (pending.length) window.addEventListener('scroll', check, { passive: true });
    }

    /* ---------- Guardados (corazón): la lista queda solo en el navegador de la persona ---------- */
    {
        const KEY = 'ga_saved';
        const MAX = 30;
        const safeImg = (src) => (typeof src === 'string' && (/^https:\/\//.test(src) || /^\/(?!\/)/.test(src)) ? src : '');
        const safeUrl = (url) => (typeof url === 'string' && /^\/catalogo\/[\w-]+\/$/.test(url) ? url : '');
        const read = () => {
            try { const list = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(list) ? list.filter((x) => x && safeUrl(x.url)) : []; }
            catch (e) { return []; }
        };
        const write = (list) => { try { localStorage.setItem(KEY, JSON.stringify(list.slice(0, MAX))); } catch (e) { /* modo privado */ } };

        const paint = () => {
            const list = read();
            const urls = new Set(list.map((x) => x.url));
            document.querySelectorAll('[data-fav]').forEach((btn) => {
                const on = urls.has(btn.dataset.url);
                btn.setAttribute('aria-pressed', on ? 'true' : 'false');
                btn.classList.toggle('is-saved', on);
                const icon = btn.querySelector('i');
                if (icon) icon.className = on ? 'bi bi-heart-fill' : 'bi bi-heart';
                const label = btn.querySelector('[data-fav-label]');
                if (label) label.textContent = on ? 'Guardado' : 'Guardar';
                const name = btn.dataset.title || '';
                btn.setAttribute('aria-label', (on ? 'Quitar de guardados ' : 'Guardar ') + name);
            });
            document.querySelectorAll('[data-saved-count]').forEach((el) => {
                el.textContent = String(list.length);
                el.hidden = !list.length;
            });
            return list;
        };

        document.addEventListener('click', (e) => {
            const btn = e.target.closest('[data-fav]');
            if (!btn) return;
            e.preventDefault();
            e.stopPropagation();
            const url = btn.dataset.url;
            let list = read();
            if (list.some((x) => x.url === url)) {
                list = list.filter((x) => x.url !== url);
            } else {
                list = [{ url, title: btn.dataset.title, year: btn.dataset.year, price: btn.dataset.price, img: btn.dataset.img }, ...list];
                btn.classList.remove('pop'); void btn.offsetWidth; btn.classList.add('pop');
            }
            write(list);
            paint();
            renderPage();
        });

        const grid = document.querySelector('[data-saved-list]');
        const renderPage = () => {
            if (!grid) return;
            const list = read();
            grid.textContent = '';
            list.forEach((x) => {
                const card = document.createElement('article');
                card.className = 'saved-item';
                const a = document.createElement('a');
                a.href = x.url;
                a.className = 'saved-link';
                const media = document.createElement('span');
                media.className = 'recent-media';
                const src = safeImg(x.img);
                if (src) {
                    const img = document.createElement('img');
                    img.src = src; img.alt = ''; img.loading = 'lazy'; img.decoding = 'async';
                    media.appendChild(img);
                }
                const year = document.createElement('span');
                year.className = 'recent-year tnum';
                year.textContent = String(x.year || '');
                const title = document.createElement('strong');
                title.textContent = String(x.title || '');
                const price = document.createElement('span');
                price.className = 'recent-price tnum';
                price.textContent = String(x.price || '');
                a.append(media, year, title, price);
                const remove = document.createElement('button');
                remove.type = 'button';
                remove.className = 'car-fav is-saved';
                remove.dataset.fav = '';
                remove.dataset.url = x.url;
                remove.dataset.title = String(x.title || '');
                remove.setAttribute('aria-pressed', 'true');
                remove.setAttribute('aria-label', 'Quitar de guardados ' + String(x.title || ''));
                remove.innerHTML = '<i class="bi bi-heart-fill" aria-hidden="true"></i>';
                card.append(a, remove);
                grid.appendChild(card);
            });
            const empty = document.querySelector('[data-saved-empty]');
            const note = document.querySelector('[data-saved-note]');
            if (empty) empty.hidden = list.length > 0;
            if (note) note.hidden = list.length === 0;
        };

        paint();
        renderPage();
        window.addEventListener('storage', (e) => { if (e.key === KEY) { paint(); renderPage(); } });
    }

    /* ---------- Vistos recientemente (guardado solo en el navegador de la persona) ---------- */
    {
        const KEY = 'ga_recent';
        const MAX = 8;
        const read = () => {
            try { const list = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(list) ? list : []; }
            catch (e) { return []; }
        };
        const safeImg = (src) => (typeof src === 'string' && (/^https:\/\//.test(src) || /^\/(?!\/)/.test(src)) ? src : '');
        const safeUrl = (url) => (typeof url === 'string' && /^\/catalogo\/[\w-]+\/$/.test(url) ? url : '');

        const save = document.querySelector('[data-recent-save]');
        const current = save ? save.dataset.url : '';
        let list = read();
        if (save) {
            const item = { url: save.dataset.url, title: save.dataset.title, year: save.dataset.year, price: save.dataset.price, img: save.dataset.img };
            list = [item, ...list.filter((x) => x && x.url !== item.url)].slice(0, MAX);
            try { localStorage.setItem(KEY, JSON.stringify(list)); } catch (e) { /* modo privado: no se guarda */ }
        }

        const section = document.querySelector('[data-recent]');
        const row = section && section.querySelector('[data-recent-row]');
        const items = list.filter((x) => x && safeUrl(x.url) && x.url !== current).slice(0, 6);
        if (row && items.length) {
            items.forEach((x) => {
                const a = document.createElement('a');
                a.className = 'recent-item';
                a.href = safeUrl(x.url);
                const media = document.createElement('span');
                media.className = 'recent-media';
                const src = safeImg(x.img);
                if (src) {
                    const img = document.createElement('img');
                    img.src = src; img.alt = ''; img.loading = 'lazy'; img.decoding = 'async';
                    media.appendChild(img);
                }
                const meta = document.createElement('span');
                meta.className = 'recent-year tnum';
                meta.textContent = String(x.year || '');
                const title = document.createElement('strong');
                title.textContent = String(x.title || '');
                const price = document.createElement('span');
                price.className = 'recent-price tnum';
                price.textContent = String(x.price || '');
                a.append(media, meta, title, price);
                row.appendChild(a);
            });
            section.hidden = false;
        }
    }

    /* ---------- Calculadora de cuotas en la ficha (sistema francés, solo estimativa) ---------- */
    document.querySelectorAll('[data-calc]').forEach((box) => {
        const price = Number(box.dataset.price) || 0;
        const rate = (Number(box.dataset.rate) || 0) / 100 / 12;
        const symbol = box.dataset.symbol || '$';
        const down = box.querySelector('[data-calc-down]');
        const used = box.querySelector('[data-calc-used]');
        const fmt = (n) => `${symbol} ${Math.round(n).toLocaleString('es-AR')}`;
        const usedValue = () => Number((used.value || '').replace(/\D/g, '')) || 0;
        const terms = () => Number((box.querySelector('[data-calc-terms]:checked') || {}).value) || 12;

        const update = () => {
            const downAmount = price * Number(down.value) / 100;
            const usedAmount = Math.min(usedValue(), downAmount);
            const cash = downAmount - usedAmount;
            const balance = price - downAmount;
            const n = terms();
            const fee = rate > 0 ? balance * rate / (1 - Math.pow(1 + rate, -n)) : balance / n;
            box.querySelector('[data-calc-down-out]').textContent = `${down.value}% | ${fmt(downAmount)}`;
            box.querySelector('[data-calc-fee]').textContent = `${n} cuotas de ${fmt(fee)}`;
            box.querySelector('[data-calc-detail]').textContent = usedAmount
                ? `Anticipo: ${fmt(usedAmount)} con tu usado y ${fmt(cash)} en efectivo. Saldo ${fmt(balance)}.`
                : `Anticipo ${fmt(downAmount)} y saldo ${fmt(balance)}.`;
            const msg = `Hola, quiero consultar la financiación del ${box.dataset.title}: anticipo ${fmt(downAmount)}`
                + (usedAmount ? ` (con mi usado por ${fmt(usedAmount)})` : '')
                + ` y ${n} cuotas de ${fmt(fee)} aprox.`;
            box.querySelector('[data-calc-send]').href = `https://wa.me/${box.dataset.wa}?text=${encodeURIComponent(msg)}`;
        };
        used.addEventListener('input', () => {
            const v = usedValue();
            used.value = v ? v.toLocaleString('es-AR') : '';
            update();
        });
        box.addEventListener('input', update);
        box.addEventListener('change', update);
        update();
    });

    /* ---------- Contacto: "Abierto ahora" y el día de hoy marcado en la tabla, con la hora de Córdoba ---------- */
    const scheduleEl = document.getElementById('schedule-data');
    if (scheduleEl) {
        const week = JSON.parse(scheduleEl.textContent); // lunes a domingo: [["09:00","13:00"], ...]
        const days = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'];
        const toMin = (t) => { const [h, m] = t.split(':').map(Number); return h * 60 + m; };
        const show = (t) => { const [h, m] = t.split(':'); return m === '00' ? String(Number(h)) : `${Number(h)}:${m}`; };
        const parts = Object.fromEntries(new Intl.DateTimeFormat('en-US', {
            timeZone: 'America/Argentina/Cordoba', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
        }).formatToParts(new Date()).map((p) => [p.type, p.value]));
        const today = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].indexOf(parts.weekday);
        const now = Number(parts.hour) * 60 + Number(parts.minute);

        if (today >= 0 && week.some((d) => d.length)) {
            const current = week[today].find(([a, b]) => now >= toMin(a) && now < toMin(b));
            let text;
            if (current) {
                text = `Abierto ahora. Cierra a las ${show(current[1])}`;
            } else {
                const later = week[today].find(([a]) => toMin(a) > now);
                if (later) {
                    text = `Cerrado ahora. Abre hoy a las ${show(later[0])}`;
                } else {
                    for (let i = 1; i <= 7; i += 1) {
                        const d = (today + i) % 7;
                        if (week[d].length) {
                            const when = i === 1 ? 'mañana' : `el ${days[d].toLowerCase()}`;
                            text = `Cerrado ahora. Abre ${when} a las ${show(week[d][0][0])}`;
                            break;
                        }
                    }
                }
            }
            document.querySelectorAll('[data-open-status]').forEach((el) => {
                el.textContent = text;
                el.classList.toggle('is-open', Boolean(current));
                el.hidden = false;
            });

            // Filas agrupadas: data-days="0-4" es lunes a viernes
            const row = [...document.querySelectorAll('[data-hours] [data-days]')].find((el) => {
                const [first, last] = el.dataset.days.split('-').map(Number);
                return today >= first && today <= last;
            });
            if (row) {
                row.classList.add('is-today');
                row.querySelector('.hours-today').hidden = false;
            }
        }
    }
})();
