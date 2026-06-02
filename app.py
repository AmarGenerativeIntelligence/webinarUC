"""
Calculadora de resistencia de vigas — aplicación Flask monolítica.

Levanta un servidor en http://localhost:8080 que sirve una interfaz web
con visualización 3D (rotable con el ratón) de una viga rectangular y un
endpoint de cálculo de su resistencia estructural.

Modelo mecánico:
  - Viga rectangular simplemente apoyada (biapoyada).
  - Carga puntual centrada (P) o carga uniformemente distribuida (q).
  - Teoría de Euler-Bernoulli (flexión simple).

Ejecutar:
    python app.py
"""

from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

# Materiales: límite elástico (fy) en MPa y módulo de Young (E) en GPa.
MATERIALES = {
    "acero_s275":   {"nombre": "Acero S275",        "fy": 275.0, "E": 210.0},
    "acero_s355":   {"nombre": "Acero S355",        "fy": 355.0, "E": 210.0},
    "aluminio":     {"nombre": "Aluminio 6061-T6",  "fy": 240.0, "E": 69.0},
    "madera_c24":   {"nombre": "Madera laminada C24","fy": 24.0,  "E": 11.0},
    "hormigon":     {"nombre": "Hormigón HA-30",    "fy": 30.0,  "E": 30.0},
}


def calcular_resistencia(L, b, h, material, factor_seguridad, tipo_carga, carga):
    """
    Calcula la resistencia a flexión de una viga biapoyada.

    Parámetros (unidades SI de entrada del usuario):
      L  -> longitud de la viga [m]
      b  -> ancho de la sección [mm]
      h  -> canto/altura de la sección [mm]
      material         -> clave en MATERIALES
      factor_seguridad -> coeficiente de seguridad (>1)
      tipo_carga       -> "puntual" o "distribuida"
      carga            -> carga aplicada [kg]  (puntual: total ; distribuida: total sobre la viga)

    Devuelve un diccionario con los resultados del análisis.
    """
    mat = MATERIALES.get(material, MATERIALES["acero_s275"])

    # --- Geometría de la sección (a metros) ---
    b_m = b / 1000.0
    h_m = h / 1000.0

    # Momento de inercia I [m^4] y módulo resistente W [m^3] de sección rectangular.
    I = (b_m * h_m ** 3) / 12.0
    W = (b_m * h_m ** 2) / 6.0

    # --- Propiedades del material ---
    fy = mat["fy"] * 1e6          # Pa
    E = mat["E"] * 1e9            # Pa
    sigma_adm = fy / factor_seguridad   # tensión admisible [Pa]

    g = 9.81  # gravedad [m/s^2]

    # --- Carga aplicada (kg -> N) ---
    F = carga * g  # fuerza total en Newton

    # --- Momento flector máximo y deflexión según tipo de carga ---
    if tipo_carga == "distribuida":
        # carga uniforme q = F / L  [N/m]
        q = F / L
        M_max = q * L ** 2 / 8.0
        # flecha máxima (centro): 5 q L^4 / (384 E I)
        flecha = (5.0 * q * L ** 4) / (384.0 * E * I) if I > 0 else 0.0
        # capacidad: q_adm tal que M = sigma_adm * W  ->  carga total admisible
        M_adm = sigma_adm * W
        F_adm = 8.0 * M_adm / L          # carga total admisible [N]
    else:  # puntual centrada
        M_max = F * L / 4.0
        flecha = (F * L ** 3) / (48.0 * E * I) if I > 0 else 0.0
        M_adm = sigma_adm * W
        F_adm = 4.0 * M_adm / L          # carga puntual admisible [N]

    carga_max_kg = F_adm / g             # carga máxima admisible [kg]

    # --- Tensión real y comprobación ---
    sigma_real = M_max / W if W > 0 else float("inf")
    # Aprovechamiento (ratio de utilización): >1 significa que NO resiste.
    ratio = sigma_real / sigma_adm if sigma_adm > 0 else float("inf")
    resiste = ratio <= 1.0

    # Flecha límite habitual L/300 (servicio)
    flecha_limite = L / 300.0
    flecha_ok = flecha <= flecha_limite

    return {
        "material": mat["nombre"],
        "I_mm4": I * 1e12,                       # mm^4
        "W_mm3": W * 1e9,                         # mm^3
        "momento_flector_kNm": M_max / 1000.0,   # kN·m
        "tension_real_MPa": sigma_real / 1e6,
        "tension_admisible_MPa": sigma_adm / 1e6,
        "ratio_utilizacion": ratio,
        "resiste": bool(resiste),
        "carga_max_kg": carga_max_kg,
        "carga_aplicada_kg": carga,
        "flecha_mm": flecha * 1000.0,
        "flecha_limite_mm": flecha_limite * 1000.0,
        "flecha_ok": bool(flecha_ok),
        "geometria": {"L": L, "b": b, "h": h},
    }


@app.route("/")
def index():
    return render_template("index.html", materiales=MATERIALES)


@app.route("/api/calcular", methods=["POST"])
def api_calcular():
    datos = request.get_json(force=True)
    try:
        L = float(datos["L"])
        b = float(datos["b"])
        h = float(datos["h"])
        material = str(datos["material"])
        factor_seguridad = float(datos["factor_seguridad"])
        tipo_carga = str(datos["tipo_carga"])
        carga = float(datos["carga"])

        if min(L, b, h, factor_seguridad) <= 0 or carga < 0:
            return jsonify({"error": "Todos los parámetros deben ser positivos."}), 400

        resultado = calcular_resistencia(
            L, b, h, material, factor_seguridad, tipo_carga, carga
        )
        return jsonify(resultado)
    except (KeyError, ValueError, TypeError) as e:
        return jsonify({"error": f"Parámetros inválidos: {e}"}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
