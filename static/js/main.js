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

    /* Fotos: aparecen suave cuando terminan de cargar */
    document.querySelectorAll('.car-media img').forEach((img) => {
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
            if (reduce) done(); else setTimeout(done, 1000);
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
        let hovered = false;
        let focused = false;
        function setPaused() {
            root.classList.toggle('is-paused', stopped || touched || hovered || focused || document.hidden);
        }
        root.addEventListener('mouseenter', () => { hovered = true; setPaused(); });
        root.addEventListener('mouseleave', () => { hovered = false; setPaused(); });
        root.addEventListener('focusin', () => { focused = true; setPaused(); });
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

    /* --- Índice de etapas: muestra en qué parte de la portada va el usuario --- */
    const stages = Array.from(document.querySelectorAll('[data-stage]'));
    if (stages.length > 2) {
        const nav = document.createElement('nav');
        nav.className = 'stage-index';
        nav.setAttribute('aria-label', 'Secciones de la página');
        nav.innerHTML = '<span class="stage-rail" aria-hidden="true"><span class="stage-fill"></span></span><ol></ol>';
        const list = nav.querySelector('ol');
        const fill = nav.querySelector('.stage-fill');
        const links = stages.map((sec, i) => {
            if (!sec.id) sec.id = 'etapa-' + (i + 1);
            const li = document.createElement('li');
            const a = document.createElement('a');
            a.href = '#' + sec.id;
            a.innerHTML = '<span class="stage-tick" aria-hidden="true"></span><span class="stage-name"></span>';
            a.querySelector('.stage-name').textContent = sec.dataset.stage;
            li.appendChild(a);
            list.appendChild(li);
            return a;
        });
        const bar = document.createElement('div');
        bar.className = 'stage-bar';
        bar.setAttribute('aria-hidden', 'true');
        document.body.append(nav);
        (document.querySelector('.site-header') || document.body).append(bar);

        let current = -1;
        let ticking = false;
        const update = () => {
            ticking = false;
            const max = document.documentElement.scrollHeight - window.innerHeight;
            const p = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
            fill.style.transform = `scaleY(${p})`;
            bar.style.transform = `scaleX(${p})`;
            const line = window.innerHeight * 0.4;
            let active = 0;
            stages.forEach((sec, i) => { if (sec.getBoundingClientRect().top <= line) active = i; });
            if (p > 0.995) active = stages.length - 1;
            if (active !== current) {
                current = active;
                links.forEach((a, i) => {
                    a.classList.toggle('is-past', i < active);
                    if (i === active) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
                });
            }
            nav.classList.toggle('is-visible', window.scrollY > 120);
        };
        const onScroll = () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } };
        window.addEventListener('scroll', onScroll, { passive: true });
        window.addEventListener('resize', onScroll, { passive: true });
        update();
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
})();
