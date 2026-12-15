
import app as aplicacion
import requests



def test_pagina_principal(cliente):
    """Verifica que la página principal cargue correctamente."""

    respuesta = cliente.get("/")

    assert respuesta.status_code == 200
    assert b"Aplicaci\xc3\xb3n del Clima" in respuesta.data


def test_consultar_ciudad_exitosa(cliente, monkeypatch, respuesta_falsa):
    """Verifica que se pueda consultar una ciudad."""

    def respuesta_simulada(url, **kwargs):

        if "geocoding" in url:
            return respuesta_falsa({
                "results": [{
                    "name": "Resistencia",
                    "country": "Argentina",
                    "latitude": -27.45,
                    "longitude": -58.98
                }]
            })

        return respuesta_falsa({
            "current": {
                "temperature_2m": 24.1,
                "apparent_temperature": 27.0,
                "relative_humidity_2m": 80,
                "wind_speed_10m": 7.6,
                "weather_code": 0
            }
        })

    monkeypatch.setattr(
        aplicacion.requests,
        "get",
        respuesta_simulada
    )

    respuesta = cliente.post(
        "/",
        data={"ciudad": "Resistencia"},
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert b"Resistencia" in respuesta.data
    assert b"24.1" in respuesta.data
    assert b"80" in respuesta.data


def test_ciudad_inexistente(cliente, monkeypatch, respuesta_falsa):
    """Verifica el mensaje cuando no existe la ciudad."""

    monkeypatch.setattr(
        aplicacion.requests,
        "get",
        lambda *args, **kwargs: respuesta_falsa({})
    )

    respuesta = cliente.post(
        "/",
        data={"ciudad": "CiudadInexistente12345"},
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert b"No se encontr" in respuesta.data


def test_campo_ciudad_vacio(cliente):


    respuesta = cliente.post(
        "/",
        data={"ciudad": ""}
    )

    assert respuesta.status_code == 302

    resultado = cliente.get("/")

    assert b"Ingres" in resultado.data
    assert b"ciudad" in resultado.data.lower()
    

def test_error_de_conexion(cliente, monkeypatch):
    """Verifica el comportamiento cuando no hay conexión."""



    def error_conexion(*args, **kwargs):
        raise requests.ConnectionError("Sin conexión")

    monkeypatch.setattr(
        aplicacion.requests,
        "get",
        error_conexion
    )

    respuesta = cliente.post(
        "/",
        data={"ciudad": "Resistencia"},
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert b"No se pudo obtener el clima" in respuesta.data


def test_timeout_api(cliente, monkeypatch):
    """Verifica el comportamiento cuando la API tarda demasiado."""


    def error_timeout(*args, **kwargs):
        raise requests.Timeout("Tiempo de espera agotado")

    monkeypatch.setattr(
        aplicacion.requests,
        "get",
        error_timeout
    )

    respuesta = cliente.post(
        "/",
        data={"ciudad": "Resistencia"},
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert b"No se pudo obtener el clima" in respuesta.data


def test_error_http_api(cliente, monkeypatch):
    """Verifica el comportamiento ante un error HTTP."""


    class RespuestaError:

        def raise_for_status(self):
            raise requests.HTTPError("Error 500")

    monkeypatch.setattr(
        aplicacion.requests,
        "get",
        lambda *args, **kwargs: RespuestaError()
    )

    respuesta = cliente.post(
        "/",
        data={"ciudad": "Resistencia"},
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert b"No se pudo obtener el clima" in respuesta.data



def test_error_demasiadas_solicitudes(cliente, monkeypatch):
    """Verifica el mensaje cuando la API responde con HTTP 429."""

    def error_429(*args, **kwargs):
        respuesta = requests.Response()
        respuesta.status_code = 429

        raise requests.HTTPError(
            "429 Too Many Requests",
            response=respuesta
        )

    monkeypatch.setattr(
        aplicacion.requests,
        "get",
        error_429
    )

    respuesta = cliente.post(
        "/",
        data={"ciudad": "Resistencia"},
        follow_redirects=True
    )

    assert respuesta.status_code == 200
    assert b"demasiadas solicitudes" in respuesta.data.lower()

def test_cache_evitar_consulta_repetida(
    cliente, monkeypatch, respuesta_falsa
):
    """Verifica que la segunda consulta utilice la caché."""

    llamadas = {"cantidad": 0}

    def respuesta_simulada(url, **kwargs):
        llamadas["cantidad"] += 1

        if "geocoding" in url:
            return respuesta_falsa({
                "results": [{
                    "name": "Resistencia",
                    "country": "Argentina",
                    "latitude": -27.45,
                    "longitude": -58.98
                }]
            })

        return respuesta_falsa({
            "current": {
                "temperature_2m": 24.1,
                "apparent_temperature": 27.0,
                "relative_humidity_2m": 80,
                "wind_speed_10m": 7.6,
                "weather_code": 0
            }
        })

    monkeypatch.setattr(
        aplicacion.requests,
        "get",
        respuesta_simulada
    )

    cliente.post(
        "/",
        data={"ciudad": "Resistencia"},
        follow_redirects=True
    )

    cliente.post(
        "/",
        data={"ciudad": "Resistencia"},
        follow_redirects=True
    )

    assert llamadas["cantidad"] == 2
    
