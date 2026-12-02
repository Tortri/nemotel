"""Comprobaciones del kit de arranque para los compañeros: que lo que prometen la guía,
CODEOWNERS y el flujo de pruebas exista de verdad y siga siendo válido."""

from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from app.main import app
from app.modules import __path__ as RUTAS_MODULOS

RAIZ = Path(__file__).resolve().parents[2]


def test_las_rutas_de_codeowners_existen():
    rutas = []
    for linea in (RAIZ / ".github" / "CODEOWNERS").read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#"):
            rutas.append(linea.split()[0])
    assert len(rutas) >= 10
    inexistentes = [r for r in rutas if not (RAIZ / r.lstrip("/")).exists()]
    assert inexistentes == []


def test_codeowners_deja_los_modulos_como_marcadores():
    texto = (RAIZ / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
    # Los responsables de cada módulo se rellenan después: no puede haber un usuario inventado
    activas = [l for l in texto.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    assert not any("/modules/logs" in l or "/modules/asistente" in l or "seguridad" in l for l in activas)
    assert "@usuario" in texto


def test_el_flujo_de_pruebas_es_valido_y_ejecuta_pytest_en_backend():
    flujo = yaml.safe_load((RAIZ / ".github" / "workflows" / "pruebas.yml").read_text(encoding="utf-8"))
    # PyYAML interpreta la clave `on` como el booleano True
    disparadores = flujo.get("on", flujo.get(True))
    assert disparadores["push"]["branches"] == ["main"]
    assert "pull_request" in disparadores
    pasos = flujo["jobs"]["pytest"]["steps"]
    ejecutar = next(p for p in pasos if p.get("run") == "pytest")
    assert ejecutar["working-directory"] == "backend"
    assert any(p.get("uses", "").startswith("actions/checkout@") for p in pasos)
    assert any(p.get("run", "").startswith("pip install -r backend/requirements.txt") for p in pasos)


def test_la_plantilla_de_pull_request_trae_la_lista_de_comprobacion():
    texto = (RAIZ / ".github" / "pull_request_template.md").read_text(encoding="utf-8")
    assert texto.count("- [ ]") >= 8
    assert "pytest" in texto and "nodata" in texto


def test_la_guia_nombra_ficheros_que_existen():
    guia = (RAIZ / "docs" / "MODULOS.md").read_text(encoding="utf-8")
    for ruta in [
        "backend/app/modules/_plantilla",
        "frontend/js/modules/_plantilla",
        "backend/tests/test_plantilla.py",
        ".github/CODEOWNERS",
        "backend/requirements.txt",
        "frontend/js/modules/registry.js",
    ]:
        assert ruta in guia, f"la guía no menciona {ruta}"
        assert (RAIZ / ruta).exists(), ruta


def test_cada_modulo_del_backend_cumple_el_contrato_minimo():
    # Contrato mínimo para que main.py lo monte y la guía se pueda seguir: router.py y schemas.py
    nombres = [p.name for p in Path(RUTAS_MODULOS[0]).iterdir() if p.is_dir() and not p.name.startswith(("_", "."))]
    assert "salud" in nombres
    for nombre in nombres:
        carpeta = Path(RUTAS_MODULOS[0]) / nombre
        assert (carpeta / "router.py").is_file(), f"{nombre}: falta router.py"
        assert (carpeta / "schemas.py").is_file(), f"{nombre}: falta schemas.py"


def test_los_modulos_montados_son_los_que_no_empiezan_por_guion_bajo():
    rutas = TestClient(app).get("/openapi.json").json()["paths"]
    assert "/api/salud/meta" in rutas
    assert not any(r.startswith(("/api/_plantilla", "/api/plantilla")) for r in rutas)


def test_los_scripts_de_arranque_existen_son_ejecutables_y_tienen_sintaxis_valida():
    import os
    import subprocess
    from pathlib import Path

    scripts = Path(__file__).resolve().parents[2] / "scripts"
    for nombre in ("arrancar.sh", "parar.sh"):
        fichero = scripts / nombre
        assert os.access(fichero, os.X_OK), f"{nombre} no es ejecutable"
        assert subprocess.run(["bash", "-n", str(fichero)]).returncode == 0
    assert "--mock" in (scripts / "arrancar.sh").read_text(encoding="utf-8")
