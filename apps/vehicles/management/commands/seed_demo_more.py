"""Suma unidades de demostración (5 motos y 7 autos) con fotos libres de Unsplash.

No duplica: si ya existe una unidad con la misma marca, modelo y año, la saltea.
Uso: python manage.py seed_demo_more
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.vehicles.models import Brand, Vehicle, VehicleImage

U = 'https://images.unsplash.com/{}?auto=format&fit=crop&w=1200&q=80'
V = Vehicle

UNITS = [
    # ---------- Motos ----------
    dict(brand='Royal Enfield', model_name='Continental GT 650', version='Café racer bicilíndrica', year=2022, mileage=12400,
         price='9800000', body_type=V.BodyType.MOTO_CALLE, displacement=648, transmission=V.Transmission.MANUAL,
         engine='648 cc bicilíndrico 47 CV', color='Verde oscuro', is_featured=False,
         short_description='Café racer con manillar bajo y asiento monoplaza. Service al día.',
         description='Unidad de uso particular, con escape original y manuales. Papeles listos para transferir.',
         safety='ABS doble canal\nFrenos a disco delantero y trasero', comfort='Asiento monoplaza\nTablero analógico doble',
         photos=['photo-1502744688674-c619d1586c9e']),
    dict(brand='Ducati', model_name='Panigale V2', version='955 cc Superquadro', year=2021, mileage=9500,
         price='24500000', body_type=V.BodyType.MOTO_CALLE, displacement=955, transmission=V.Transmission.MANUAL,
         engine='955 cc bicilíndrico 155 CV', color='Rojo Ducati', is_featured=True,
         short_description='Deportiva con quickshifter y modos de manejo. Siempre en cochera.',
         description='Única dueña, sin caídas. Cubiertas con menos de 2.000 km y service oficial hecho.',
         safety='ABS en curva\nControl de tracción\nControl de wheelie', comfort='Quickshifter bidireccional\nTablero TFT color\nModos de manejo',
         photos=['photo-1767275090613-adb6fbd16172', 'photo-1767275090329-331c0ffb1005']),
    dict(brand='Husqvarna', model_name='TE 300', version='Enduro 2T', year=2022, mileage=3200,
         price='11900000', body_type=V.BodyType.MOTO_ENDURO, displacement=293, transmission=V.Transmission.MANUAL,
         engine='293 cc 2 tiempos inyección', color='Blanco y azul', is_featured=False,
         short_description='Enduro lista para usar, con protecciones de motor y manos.',
         description='Uso recreativo, mantenimiento con planilla. Se entrega con cubiertas nuevas.',
         safety='Cubre manos\nCubre cárter', comfort='Arranque eléctrico\nSuspensión WP regulable',
         photos=['photo-1514826863517-464eed44915d']),
    dict(brand='Vespa', model_name='Primavera 150', version='i-get', year=2023, mileage=4500,
         price='5400000', body_type=V.BodyType.MOTO_SCOOTER, displacement=155, transmission=V.Transmission.AUTOMATICA,
         engine='155 cc 4 tiempos', color='Amarillo', is_featured=False,
         short_description='Scooter clásico, automático y económico para la ciudad.',
         description='Como nuevo, con baúl trasero y parabrisas corto. Primer service hecho.',
         safety='Freno a disco delantero', comfort='Baúl trasero\nGuantera con puerto USB',
         photos=['photo-1622310731541-50eaebc5c38d']),
    dict(brand='Yamaha', model_name='XMAX 300', version='Tech Max', year=2022, mileage=11000,
         price='8900000', body_type=V.BodyType.MOTO_SCOOTER, displacement=292, transmission=V.Transmission.AUTOMATICA,
         engine='292 cc 28 CV', color='Gris mate', is_featured=False,
         short_description='Maxi scooter para ruta y ciudad, con lugar para dos cascos bajo el asiento.',
         description='Uso diario a trabajo, service oficial. Se entrega con soporte de baúl.',
         safety='ABS\nControl de tracción', comfort='Llave de proximidad\nParabrisas regulable\nToma 12 V',
         photos=['photo-1697450964169-c32b21b550ae']),
    # ---------- Autos ----------
    dict(brand='Ford', model_name='Ranger', version='3.0 V6 Wildtrak 4x4 AT', year=2023, mileage=25000,
         price='46900000', body_type=V.BodyType.PICKUP, transmission=V.Transmission.AUTOMATICA, fuel_type=V.FuelType.DIESEL,
         traction=V.Traction.CUATRO, doors=4, engine='3.0 V6 Turbo Diésel 250 CV', color='Naranja', is_featured=True,
         short_description='Ranger nueva generación con defensa, barras y llantas off-road.',
         description='Única dueña, service oficial Ford. Accesorios instalados en concesionario, con factura.',
         safety='9 airbags\nControl de estabilidad\nFrenado autónomo de emergencia\nCámara 360°',
         comfort='Pantalla vertical de 12"\nClimatizador bizona\nApple CarPlay y Android Auto',
         photos=['photo-1770096171604-2e6f19fc33c0', 'photo-1770096171602-032ad857cb23']),
    dict(brand='Ford', model_name='Ranger', version='3.0 TD XL 4x2', year=2009, mileage=212000,
         price='11800000', body_type=V.BodyType.PICKUP, transmission=V.Transmission.MANUAL, fuel_type=V.FuelType.DIESEL,
         traction=V.Traction.TRASERA, doors=2, engine='3.0 Turbo Diésel 163 CV', color='Negro', is_featured=False,
         short_description='Ranger de trabajo, mecánica sana y papeles al día.',
         description='Cabina simple, ideal para campo u obra. Cubiertas al 70%.',
         safety='Doble airbag frontal', comfort='Aire acondicionado\nDirección asistida',
         photos=['photo-1682428603932-94780ca0f94f']),
    dict(brand='Volkswagen', model_name='Golf', version='GTI 2.0 TSI DSG', year=2019, mileage=52000,
         price='29500000', body_type=V.BodyType.HATCHBACK, transmission=V.Transmission.AUTOMATICA,
         traction=V.Traction.DELANTERA, doors=5, engine='2.0 TSI 230 CV', color='Blanco', is_featured=False,
         short_description='GTI con caja DSG y tablero digital. Sin choques.',
         description='Mantenimiento en VW oficial, cubiertas nuevas. Llantas originales de 18".',
         safety='7 airbags\nControl de estabilidad\nSensor de estacionamiento',
         comfort='Tablero digital Active Info Display\nTecho solar\nClimatizador bizona',
         photos=['photo-1680416825319-14f8091e5aeb']),
    dict(brand='Toyota', model_name='FJ Cruiser', version='4.0 V6 4x4 AT', year=2014, mileage=96000,
         price='36500000', body_type=V.BodyType.SUV, transmission=V.Transmission.AUTOMATICA,
         traction=V.Traction.CUATRO, doors=5, engine='4.0 V6 260 CV', color='Gris claro', is_featured=True,
         short_description='Todoterreno con reductora, barras de techo y llantas negras.',
         description='Importada, papeles al día. Muy cuidada, nunca hizo off-road extremo.',
         safety='6 airbags\nControl de tracción activo\nBloqueo de diferencial trasero',
         comfort='Aire acondicionado\nPuertas traseras suicidas\nBarras de techo',
         photos=['photo-1621786805943-572c1dab0ae1']),
    dict(brand='Honda', model_name='Fit', version='1.5 EXL CVT', year=2018, mileage=61000,
         price='17900000', body_type=V.BodyType.HATCHBACK, transmission=V.Transmission.AUTOMATICA,
         traction=V.Traction.DELANTERA, doors=5, engine='1.5 i-VTEC 116 CV', color='Blanco', is_featured=False,
         short_description='El más práctico de los chicos: asientos mágicos y baúl enorme.',
         description='Uso en ciudad, siempre en cochera. Service al día.',
         safety='6 airbags\nControl de estabilidad', comfort='Asientos traseros rebatibles Magic Seat\nPantalla táctil\nCámara de retroceso',
         photos=['photo-1609676671207-d021525a635d']),
    dict(brand='Mitsubishi', model_name='Lancer Evolution', version='VI 2.0 Turbo AWD', year=2000, mileage=141000,
         price='21500000', body_type=V.BodyType.SEDAN, transmission=V.Transmission.MANUAL,
         traction=V.Traction.INTEGRAL, doors=4, engine='2.0 Turbo 280 CV', color='Blanco', is_featured=False,
         short_description='Clásico deportivo japonés, original y con historial de service.',
         description='Unidad de colección, sin modificaciones de motor. Ideal para entusiastas.',
         safety='Doble airbag frontal\nFrenos Brembo', comfort='Butacas Recaro\nAire acondicionado',
         photos=['photo-1560267806-265372a71e48']),
    dict(brand='Lexus', model_name='RX 350', version='3.5 V6 Luxury', year=2019, mileage=58000,
         price='52000000', body_type=V.BodyType.SUV, transmission=V.Transmission.AUTOMATICA,
         traction=V.Traction.INTEGRAL, doors=5, engine='3.5 V6 295 CV', color='Blanco perlado', is_featured=False,
         short_description='SUV de lujo, tapizado de cuero y equipo de audio Mark Levinson.',
         description='Importada, papeles al día. Mantenimiento en servicio oficial.',
         safety='10 airbags\nMonitor de punto ciego\nControl crucero adaptativo',
         comfort='Butacas calefaccionadas y ventiladas\nTecho solar\nAudio Mark Levinson',
         photos=['photo-1657180220872-3cb760683349']),
]


class Command(BaseCommand):
    help = 'Suma 5 motos y 7 autos de demostración con fotos (no duplica).'

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        for data in UNITS:
            data = dict(data)
            brand, _ = Brand.objects.get_or_create(name=data.pop('brand'))
            photos = data.pop('photos')
            if Vehicle.objects.filter(brand=brand, model_name=data['model_name'], year=data['year']).exists():
                self.stdout.write(f'  = ya estaba: {brand.name} {data["model_name"]} {data["year"]}')
                continue
            data['price'] = Decimal(data['price'])
            data['safety_equipment'] = data.pop('safety')
            data['comfort_equipment'] = data.pop('comfort')
            vehicle = Vehicle.objects.create(brand=brand, status=Vehicle.Status.AVAILABLE, **data)
            for order, photo in enumerate(photos):
                VehicleImage.objects.create(vehicle=vehicle, external_url=U.format(photo), is_cover=order == 0, order=order)
            created += 1
            self.stdout.write(f'  + {vehicle.title} ({len(photos)} foto/s)')
        self.stdout.write(self.style.SUCCESS(f'Listo: {created} unidades nuevas.'))
