import os
import urllib.request
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from apps.vehicles.models import Vehicle, VehicleImage

# Mapeo de fotos de alta resolucion por modelo de vehiculo
VEHICLE_PHOTOS = {
    'hilux': [
        {
            'url': 'https://images.unsplash.com/photo-1533473359331-0135ef1b58bf?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Frente y ángulo 3/4 - Blanco perlado',
            'is_cover': True
        },
        {
            'url': 'https://images.unsplash.com/photo-1559416523-140ddc3d238c?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Perfil lateral y altura libre al suelo',
            'is_cover': False
        },
        {
            'url': 'https://images.unsplash.com/photo-1563720223185-11003d516935?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Interior, volante multifunción y consola',
            'is_cover': False
        },
        {
            'url': 'https://images.unsplash.com/photo-1506015391300-4802dc74de2e?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Vista trasera y caja de carga',
            'is_cover': False
        },
    ],
    'amarok': [
        {
            'url': 'https://images.unsplash.com/photo-1519641471654-76ce0107ad1b?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Vista exterior delantera Highline',
            'is_cover': True
        },
        {
            'url': 'https://images.unsplash.com/photo-1508974239320-0a029497e820?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Perfil y llantas de aleación rodado 18',
            'is_cover': False
        },
        {
            'url': 'https://images.unsplash.com/photo-1542282088-72c9c27ed0cd?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Habitáculo y butacas ergonómicas',
            'is_cover': False
        },
    ],
    '208': [
        {
            'url': 'https://images.unsplash.com/photo-1541899481282-d53bffe3c35d?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Diseño exterior moderno con faros LED',
            'is_cover': True
        },
        {
            'url': 'https://images.unsplash.com/photo-1502877338535-766e1452684a?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Línea de cintura deportiva y alerón trasero',
            'is_cover': False
        },
        {
            'url': 'https://images.unsplash.com/photo-1563720223185-11003d516935?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Puesto de conducción i-Cockpit digital',
            'is_cover': False
        },
    ],
    'cruze': [
        {
            'url': 'https://images.unsplash.com/photo-1552519507-da3b142c6e3d?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Sedán elegante en color negro ébano',
            'is_cover': True
        },
        {
            'url': 'https://images.unsplash.com/photo-1590362891991-f776e747a588?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Lateral y detalles cromados de versión Premier',
            'is_cover': False
        },
        {
            'url': 'https://images.unsplash.com/photo-1542282088-72c9c27ed0cd?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Tapizados de cuero e infoentretenimiento MyLink',
            'is_cover': False
        },
    ],
    'renegade': [
        {
            'url': 'https://images.unsplash.com/photo-1533106497176-45ae19e68ba2?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Frente icónico con parrilla de 7 ranuras',
            'is_cover': True
        },
        {
            'url': 'https://images.unsplash.com/photo-1549399542-7e3f8b79c341?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Vista trasera con ópticas en X características',
            'is_cover': False
        },
        {
            'url': 'https://images.unsplash.com/photo-1563720223185-11003d516935?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Interior espacioso y pantalla táctil Uconnect',
            'is_cover': False
        },
    ],
    'gol': [
        {
            'url': 'https://images.unsplash.com/photo-1511919884226-fd3cad34687c?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Gol Trend 5 puertas blanco cristal',
            'is_cover': True
        },
        {
            'url': 'https://images.unsplash.com/photo-1502877338535-766e1452684a?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Lateral en impecable estado de chapa y pintura',
            'is_cover': False
        },
        {
            'url': 'https://images.unsplash.com/photo-1542282088-72c9c27ed0cd?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Interior cuidado sin desgastes',
            'is_cover': False
        },
    ],
    'cronos': [
        {
            'url': 'https://images.unsplash.com/photo-1621007947382-bb3c3994e3fb?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Frente moderno sedán Cronos',
            'is_cover': True
        },
        {
            'url': 'https://images.unsplash.com/photo-1583121274602-3e2820c69888?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Perfil estilizado y baúl de gran capacidad',
            'is_cover': False
        },
        {
            'url': 'https://images.unsplash.com/photo-1563720223185-11003d516935?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Tablero, climatización y pantalla multimedia',
            'is_cover': False
        },
    ],
    'corolla': [
        {
            'url': 'https://images.unsplash.com/photo-1621007947382-bb3c3994e3fb?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Corolla SEG en color gris oscuro metalizado',
            'is_cover': True
        },
        {
            'url': 'https://images.unsplash.com/photo-1552519507-da3b142c6e3d?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Vista trasera y terminaciones premium',
            'is_cover': False
        },
        {
            'url': 'https://images.unsplash.com/photo-1542282088-72c9c27ed0cd?auto=format&fit=crop&w=1200&q=80',
            'caption': 'Interior en cuero y asistencias de seguridad Toyota Safety Sense',
            'is_cover': False
        },
    ],
}

# Fotos genericas de respaldo si no coincide el modelo
FALLBACK_PHOTOS = [
    {
        'url': 'https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=1200&q=80',
        'caption': 'Vista exterior delantera',
        'is_cover': True
    },
    {
        'url': 'https://images.unsplash.com/photo-1542282088-72c9c27ed0cd?auto=format&fit=crop&w=1200&q=80',
        'caption': 'Interior y equipamiento',
        'is_cover': False
    },
    {
        'url': 'https://images.unsplash.com/photo-1552519507-da3b142c6e3d?auto=format&fit=crop&w=1200&q=80',
        'caption': 'Vista lateral',
        'is_cover': False
    }
]

class Command(BaseCommand):
    help = 'Descarga y asocia múltiples imágenes reales de prueba a cada vehículo del catálogo'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Descargando e integrando imágenes de prueba para Germán Automotores..."))
        
        vehicles = Vehicle.objects.all()
        if not vehicles.exists():
            self.stdout.write(self.style.WARNING("No hay vehículos en la base de datos. Ejecutá primero 'python manage.py seed_vehicles'."))
            return

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        total_images = 0

        for vehicle in vehicles:
            # Buscar el key del vehiculo
            key = None
            title_lower = vehicle.title.lower()
            model_lower = vehicle.model_name.lower()
            for k in VEHICLE_PHOTOS.keys():
                if k in title_lower or k in model_lower:
                    key = k
                    break

            photo_list = VEHICLE_PHOTOS.get(key, FALLBACK_PHOTOS)
            self.stdout.write(f"\nProcesando: {vehicle.title} ({len(photo_list)} fotos)...")

            # Si ya tiene imagenes, eliminarlas para actualizar limpiamente
            vehicle.images.all().delete()

            for idx, photo_info in enumerate(photo_list):
                url = photo_info['url']
                caption = photo_info['caption']
                is_cover = photo_info['is_cover']

                try:
                    req = urllib.request.Request(url, headers=headers)
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        img_bytes = resp.read()

                    filename = f"{vehicle.slug}_foto_{idx + 1}.jpg"
                    img_file = ContentFile(img_bytes, name=filename)

                    v_img = VehicleImage.objects.create(
                        vehicle=vehicle,
                        image=img_file,
                        caption=caption,
                        is_cover=is_cover,
                        order=idx
                    )
                    total_images += 1
                    cover_tag = "[PORTADA]" if is_cover else ""
                    self.stdout.write(f"  + Foto #{idx+1} agregada {cover_tag}: {caption}")
                except Exception as e:
                    self.stdout.write(self.style.ERROR(f"  - Error descargando {url}: {e}"))

        self.stdout.write(self.style.SUCCESS(f"\nCarga finalizada: se asociaron {total_images} imagenes en total."))
