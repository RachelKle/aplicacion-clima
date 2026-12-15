
from flask import Flask, render_template, request, redirect, url_for, session
import requests
from flask_caching import Cache
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
# Configuración de caché
app.config["CACHE_TYPE"] = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"] = 600

cache = Cache(app)

# Clave para manejar sesiones
app.secret_key = os.environ.get("SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("Falta configurar la variable SECRET_KEY")


def describir_clima(codigo):

    descripciones = {
        0: "Cielo despejado",
        1: "Principalmente despejado",
        2: "Parcialmente nublado",
        3: "Nublado",
        45: "Niebla",
        48: "Niebla con escarcha",
        51: "Llovizna ligera",
        53: "Llovizna moderada",
        55: "Llovizna intensa",
        61: "Lluvia ligera",
        63: "Lluvia moderada",
        65: "Lluvia intensa",
        71: "Nevada ligera",
        73: "Nevada moderada",
        75: "Nevada intensa",
        80: "Chubascos ligeros",
        81: "Chubascos moderados",
        82: "Chubascos intensos",
        95: "Tormenta",
        96: "Tormenta con granizo",
        99: "Tormenta fuerte con granizo"
    }

    return descripciones.get(codigo, "Condiciones variables")


@app.route("/", methods=["GET", "POST"])
def inicio():

    if request.method == "POST":

        ciudad = request.form.get("ciudad", "").strip()
        app.logger.info("Ciudad recibida desde el formulario: %s", ciudad)

        if not ciudad:
            session["error"] = "Ingresá el nombre de una ciudad."
            return redirect(url_for("inicio"))
                # Consultar primero la caché
        clave_cache = f"clima_{ciudad.lower()}"

        clima_guardado = cache.get(clave_cache)

        if clima_guardado:
            session["clima"] = clima_guardado
            session["ciudad"] = ciudad
            return redirect(url_for("inicio"))

        try:

            # Buscar la ciudad
            url_geocoding = "https://geocoding-api.open-meteo.com/v1/search"

            parametros_ciudad = {
                "name": ciudad,
                "count": 1,
                "language": "es",
                "format": "json"
            }

            respuesta_ciudad = requests.get(
                url_geocoding,
                params=parametros_ciudad,
                timeout=10
            )

            respuesta_ciudad.raise_for_status()

            datos_ciudad = respuesta_ciudad.json()
            resultados = datos_ciudad.get("results", [])

            if not resultados:
                session["error"] = "No se encontró la ciudad."
                return redirect(url_for("inicio"))

            ubicacion = resultados[0]

            latitud = ubicacion["latitude"]
            longitud = ubicacion["longitude"]

            # Consultar el clima
            url_clima = "https://api.open-meteo.com/v1/forecast"

            parametros_clima = {
                "latitude": latitud,
                "longitude": longitud,
                "current": (
                    "temperature_2m,"
                    "relative_humidity_2m,"
                    "apparent_temperature,"
                    "weather_code,"
                    "wind_speed_10m"
                ),
                "timezone": "auto",
                "wind_speed_unit": "kmh"
            }

            respuesta_clima = requests.get(
                url_clima,
                params=parametros_clima,
                timeout=10
            )

            respuesta_clima.raise_for_status()

            datos_clima = respuesta_clima.json()
            actual = datos_clima["current"]

            # Preparar los resultados
            clima = {
                "ciudad": ubicacion["name"],
                "pais": ubicacion.get("country", ""),
                "temperatura": actual["temperature_2m"],
                "sensacion": actual["apparent_temperature"],
                "humedad": actual["relative_humidity_2m"],
                "viento": actual["wind_speed_10m"],
                "descripcion": describir_clima(
                    actual["weather_code"]
                )
            }
            
                    # Guardar el resultado durante 10 minutos
            cache.set(clave_cache, clima, timeout=600)
            # Guardar resultados temporalmente
            session["clima"] = clima
            session["ciudad"] = ciudad

        except requests.HTTPError as error:

            app.logger.exception("Error HTTP al consultar el clima")

            if error.response is not None and error.response.status_code == 429:
                session["error"] = (
                    "El servicio recibió demasiadas solicitudes. "
                    "Esperá unos minutos e intentá nuevamente."
            )
            else:
                session["error"] = (
                    "No se pudo obtener el clima. "
                    "Verificá tu conexión e intentá nuevamente."
           )

        except (requests.RequestException, ValueError, KeyError) as error:

            app.logger.exception("Error al consultar el clima: %s", error)

            session["error"] = (
                "No se pudo obtener el clima. "
                "Verificá tu conexión e intentá nuevamente."
     )

        # Redirigir mediante GET
        return redirect(url_for("inicio"))

    # Recuperar los resultados una sola vez
    clima = session.pop("clima", None)
    ciudad = session.pop("ciudad", "")
    error = session.pop("error", None)

    return render_template(
        "index.html",
        ciudad=ciudad,
        clima=clima,
        error=error
    )


if __name__ == "__main__":
    app.run(debug=True)
