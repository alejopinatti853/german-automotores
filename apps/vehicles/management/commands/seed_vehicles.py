from django.core.management.base import BaseCommand
from apps.vehicles.models import Brand, Vehicle
from decimal import Decimal

class Command(BaseCommand):
    help = 'Carga marcas y vehículos de prueba iniciales para Germán Automotores en ARS $'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Iniciando carga de datos iniciales para Germán Automotores..."))

        brands_data = [
            'Toyota', 'Volkswagen', 'Ford', 'Chevrolet', 'Peugeot', 'Renault', 'Fiat', 'Jeep'
        ]
        brands = {}
        for b_name in brands_data:
            brand_obj, created = Brand.objects.get_or_create(name=b_name)
            brands[b_name] = brand_obj
            if created:
                self.stdout.write(f"  + Marca creada: {b_name}")

        vehicles_data = [
            {
                'title': 'Toyota Hilux 2.8 TDI SRV 4x4 Doble Cabina',
                'brand': brands['Toyota'],
                'model_name': 'Hilux',
                'version': '2.8 TDI SRV 4x4 AT',
                'year': 2021,
                'mileage': 48500,
                'price': Decimal('38500000.00'),
                'fuel_type': Vehicle.FuelType.DIESEL,
                'transmission': Vehicle.Transmission.AUTOMATICA,
                'body_type': Vehicle.BodyType.PICKUP,
                'color': 'Blanco Perlado',
                'doors': 4,
                'engine': '2.8 Turbo Diésel 204 CV',
                'status': Vehicle.Status.AVAILABLE,
                'is_featured': True,
                'short_description': 'Excelente estado, service oficial al día, cubiertas Michelin nuevas y enganche instalado.',
                'description': 'Unidad seleccionada en Germán Automotores. Primera mano, uso particular en ruta. Cuenta con tapizados de cuero, pantalla táctil con Apple CarPlay y Android Auto, control de tracción y estabilidad, cámara de retroceso y climatizador bi-zona. Documentación lista para transferir en Río Cuarto.',
            },
            {
                'title': 'Volkswagen Amarok 2.0 TDI Highline 4x2',
                'brand': brands['Volkswagen'],
                'model_name': 'Amarok',
                'version': '2.0 TDI Highline 180cv MT',
                'year': 2020,
                'mileage': 65000,
                'price': Decimal('32000000.00'),
                'fuel_type': Vehicle.FuelType.DIESEL,
                'transmission': Vehicle.Transmission.MANUAL,
                'body_type': Vehicle.BodyType.PICKUP,
                'color': 'Gris Plata',
                'doors': 4,
                'engine': '2.0 Bi-Turbo Diésel 180 CV',
                'status': Vehicle.Status.AVAILABLE,
                'is_featured': True,
                'short_description': 'Highline tope de gama en excelente estado general, lona marítima y estribos.',
                'description': 'Camioneta muy cuidada, sin detalles de chapa ni pintura. Llantas de aleación 18", sensores de estacionamiento delanteros y traseros con cámara, climatizador Climatronic. Recibimos menor en parte de pago.',
            },
            {
                'title': 'Peugeot 208 1.6 Feline Tiptronic',
                'brand': brands['Peugeot'],
                'model_name': '208',
                'version': '1.6 VTi Feline Tiptronic',
                'year': 2022,
                'mileage': 28000,
                'price': Decimal('21900000.00'),
                'fuel_type': Vehicle.FuelType.NAFTA,
                'transmission': Vehicle.Transmission.AUTOMATICA,
                'body_type': Vehicle.BodyType.HATCHBACK,
                'color': 'Gris Grafito',
                'doors': 5,
                'engine': '1.6 VTi 115 CV',
                'status': Vehicle.Status.AVAILABLE,
                'is_featured': True,
                'short_description': 'Versión Feline más equipada: techo panorámico, tablero i-Cockpit 3D y faros Full LED.',
                'description': 'Auténtica joya de la gama compacta. Único dueño, solo 28.000 km reales comprobables. Cuenta con frenado autónomo de emergencia, alerta de cambio de carril, cargador inalámbrico de celular y tapizados de Alcántara/cuero.',
            },
            {
                'title': 'Chevrolet Cruze 1.4T Premier Sedán',
                'brand': brands['Chevrolet'],
                'model_name': 'Cruze',
                'version': '1.4 Turbo Premier AT',
                'year': 2021,
                'mileage': 39000,
                'price': Decimal('23500000.00'),
                'fuel_type': Vehicle.FuelType.NAFTA,
                'transmission': Vehicle.Transmission.AUTOMATICA,
                'body_type': Vehicle.BodyType.SEDAN,
                'color': 'Negro Ébano',
                'doors': 4,
                'engine': '1.4 Turbo EcoTec 153 CV',
                'status': Vehicle.Status.AVAILABLE,
                'is_featured': True,
                'short_description': 'Motor turbo con bajo consumo y excelente respuesta. WiFi a bordo nativo.',
                'description': 'Confort de marcha insuperable. Equipamiento Premier con asientos de cuero bitono con regulación eléctrica, OnStar activo, encendido por botón y acceso sin llave, sistema de sonido premium y alerta de punto ciego.',
            },
            {
                'title': 'Jeep Renegade 1.8 Longitude AT6',
                'brand': brands['Jeep'],
                'model_name': 'Renegade',
                'version': '1.8 e-TorQ Longitude Automático',
                'year': 2020,
                'mileage': 54000,
                'price': Decimal('22800000.00'),
                'fuel_type': Vehicle.FuelType.NAFTA,
                'transmission': Vehicle.Transmission.AUTOMATICA,
                'body_type': Vehicle.BodyType.SUV,
                'color': 'Rojo Colorado',
                'doors': 5,
                'engine': '1.8 e-TorQ 130 CV',
                'status': Vehicle.Status.AVAILABLE,
                'is_featured': False,
                'short_description': 'SUV con espíritu aventurero, caja de 6 marchas y gran despeje del suelo.',
                'description': 'Mantenimientos al día en concesionario oficial. Equipado con 7 airbags, control de estabilidad y tracción, pantalla Uconnect de 8.4 pulgadas con cámara trasera, climatizador automático bizona.',
            },
            {
                'title': 'Volkswagen Gol Trend 1.6 Trendline',
                'brand': brands['Volkswagen'],
                'model_name': 'Gol Trend',
                'version': '1.6 MSI Trendline 5P',
                'year': 2018,
                'mileage': 72000,
                'price': Decimal('12500000.00'),
                'fuel_type': Vehicle.FuelType.NAFTA,
                'transmission': Vehicle.Transmission.MANUAL,
                'body_type': Vehicle.BodyType.HATCHBACK,
                'color': 'Blanco Cristal',
                'doors': 5,
                'engine': '1.6 8v 101 CV',
                'status': Vehicle.Status.AVAILABLE,
                'is_featured': False,
                'short_description': 'El auto más confiable del mercado. Mecánica noble y repuestos muy económicos.',
                'description': 'Ideal primer auto o movilidad diaria de bajo costo. Aire acondicionado, dirección asistida, frenos ABS y doble airbag frontal. RTO/ITV vigente hasta 2027.',
            },
            {
                'title': 'Fiat Cronos 1.3 GSE Precision',
                'brand': brands['Fiat'],
                'model_name': 'Cronos',
                'version': '1.3 FireFly Precision MT',
                'year': 2022,
                'mileage': 31000,
                'price': Decimal('17200000.00'),
                'fuel_type': Vehicle.FuelType.NAFTA,
                'transmission': Vehicle.Transmission.MANUAL,
                'body_type': Vehicle.BodyType.SEDAN,
                'color': 'Rojo Montecarlo',
                'doors': 4,
                'engine': '1.3 FireFly 99 CV',
                'status': Vehicle.Status.AVAILABLE,
                'is_featured': False,
                'short_description': 'El sedán más vendido de Argentina. Baúl gigante de 525 litros y excelente consumo.',
                'description': 'Excelente estado general, auxilio sin rodar. Pantalla multimedia táctil con conectividad para celular, llantas de aleación rodado 15, sensores de estacionamiento y comando de audio al volante.',
            },
            {
                'title': 'Toyota Corolla 1.8 SEG CVT',
                'brand': brands['Toyota'],
                'model_name': 'Corolla',
                'version': '1.8 SEG Automático CVT',
                'year': 2020,
                'mileage': 42000,
                'price': Decimal('26500000.00'),
                'fuel_type': Vehicle.FuelType.NAFTA,
                'transmission': Vehicle.Transmission.AUTOMATICA,
                'body_type': Vehicle.BodyType.SEDAN,
                'color': 'Gris Oscuro Metalizado',
                'doors': 4,
                'engine': '2.0 Dual VVT-i 170 CV',
                'status': Vehicle.Status.AVAILABLE,
                'is_featured': True,
                'short_description': 'Máxima confiabilidad y elegancia japonesa. Paquete Toyota Safety Sense.',
                'description': 'Versión tope de gama SEG. Control de velocidad crucero adaptativo, frenado automático pre-colisión, luces altas automáticas, interior en cuero negro, climatizador bi-zona digital.',
            }
        ]

        count = 0
        for item in vehicles_data:
            veh, created = Vehicle.objects.get_or_create(
                title=item['title'],
                defaults=item
            )
            if created:
                count += 1
                self.stdout.write(f"  + Vehículo creado: {veh.title} - $ {veh.formatted_price} ARS")

        self.stdout.write(self.style.SUCCESS(f"¡Carga completada exitosamente! Se agregaron {count} vehículos."))
