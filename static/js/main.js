/**
 * JavaScript interactivo para Germán Automotores
 */

document.addEventListener('DOMContentLoaded', () => {
    // Auto cerrar alertas flash despues de 6 segundos
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        }, 6000);
    });

    // Gallery Carousel with Synchronized Thumbnails & Controls
    const galleryCarousel = document.getElementById('vehicleGalleryCarousel');
    const thumbButtons = document.querySelectorAll('.detail-thumb-item, .vehicle-thumb-btn');
    const currentSlideNum = document.getElementById('currentSlideNum');

    if (galleryCarousel && thumbButtons.length > 0) {
        const bsCarousel = bootstrap.Carousel.getOrCreateInstance(galleryCarousel, {
            interval: false,
            wrap: true,
            touch: true,
            keyboard: true
        });

        // Click en miniatura para ir al slide correspondiente
        thumbButtons.forEach((btn, index) => {
            btn.addEventListener('click', () => {
                bsCarousel.to(index);
            });
        });

        // Evento al terminar la transición del carrusel
        galleryCarousel.addEventListener('slid.bs.carousel', (event) => {
            const activeIndex = event.to;
            if (currentSlideNum) {
                currentSlideNum.textContent = activeIndex + 1;
            }
            thumbButtons.forEach((b, idx) => {
                if (idx === activeIndex) {
                    b.classList.add('active');
                    b.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
                } else {
                    b.classList.remove('active');
                }
            });
        });
    }

    // Smooth scroll para links de ancla
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const targetId = this.getAttribute('href');
            if (targetId && targetId !== '#') {
                const targetElem = document.querySelector(targetId);
                if (targetElem) {
                    e.preventDefault();
                    targetElem.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            }
        });
    });
});
