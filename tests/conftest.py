import pytest
import app as aplicacion


@pytest.fixture
def cliente():
    aplicacion.cache.clear()
    return aplicacion.app.test_client()

@pytest.fixture
def respuesta_falsa():

    class RespuestaFalsa:

        def __init__(self, datos):
            self.datos = datos

        def raise_for_status(self):
            pass

        def json(self):
            return self.datos

    return RespuestaFalsa

def pytest_metadata(metadata):
    metadata["Proyecto"] = "Aplicación del Clima"
    metadata["Versión"] = "1.0"
    metadata["Área"] = "QA Automation"
    metadata["Framework"] = "Pytest + Flask"
    metadata["API"] = "Open-Meteo"
    
def pytest_html_report_title(report):
    report.title = "Reporte QA - Aplicación del Clima"