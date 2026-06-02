# Calculadora de Resistencia de Vigas 3D

Aplicación web **monolítica** en Flask que calcula la resistencia estructural
de una viga rectangular biapoyada y la muestra en una vista **3D rotable con el
ratón** (Three.js). Todo corre en un único servidor en `http://localhost:8080`.

## Características

- Cálculo de flexión simple (teoría de Euler-Bernoulli) para viga biapoyada.
- Carga **puntual centrada** o **uniformemente distribuida**.
- Varios materiales (acero S275/S355, aluminio, madera laminada, hormigón).
- Resultados: carga máxima admisible, momento flector, tensión real vs.
  admisible, flecha, ratio de aprovechamiento y comprobación de seguridad.
- Vista 3D interactiva de la viga que se **deforma y cambia de color**
  (verde = resiste, rojo = falla) y se puede girar, hacer zoom y desplazar.

## Modelo mecánico

Sección rectangular de ancho `b` y canto `h`:

- Momento de inercia: `I = b·h³ / 12`
- Módulo resistente: `W = b·h² / 6`
- Tensión: `σ = M / W`
- Tensión admisible: `σ_adm = fy / factor_seguridad`

| Tipo de carga | Momento máx. `M` | Flecha máx. `δ` |
|---------------|------------------|-----------------|
| Puntual `P` centrada | `P·L / 4` | `P·L³ / (48·E·I)` |
| Distribuida `q` | `q·L² / 8` | `5·q·L⁴ / (384·E·I)` |

La viga **resiste** cuando `σ_real ≤ σ_adm` (ratio de aprovechamiento ≤ 1).

## Requisitos

- Python 3.9+
- Flask (ver `requirements.txt`)

## Instalación y ejecución

```bash
# (opcional) entorno virtual
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# dependencias
pip install -r requirements.txt

# arrancar el servidor
python app.py
```

Abre el navegador en **http://localhost:8080**.

> No se utiliza Docker. Es una aplicación monolítica: basta con levantar el
> servidor Flask.

## Estructura

```
.
├── app.py              # servidor Flask + lógica de cálculo + API
├── templates/
│   └── index.html      # interfaz (formulario + visor 3D Three.js)
├── requirements.txt
└── README.md
```

## API

`POST /api/calcular` — cuerpo JSON:

```json
{
  "L": 4,
  "b": 100,
  "h": 200,
  "material": "acero_s275",
  "factor_seguridad": 1.5,
  "tipo_carga": "puntual",
  "carga": 2000
}
```

Devuelve un JSON con los resultados del análisis estructural.
