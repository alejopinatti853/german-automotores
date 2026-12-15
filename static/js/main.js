/**
 * Germán Automotores — interacción del sitio (sin dependencias).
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
            const msg = `Hola ${form.dataset.name}, quiero cotizar mi usado: ${form.modelo.value.trim()}, año ${form.anio.value}, ${km} km.`;
            window.open(`https://wa.me/${form.dataset.tradein}?text=${encodeURIComponent(msg)}`, '_blank', 'noopener');
        });
    });
})();
