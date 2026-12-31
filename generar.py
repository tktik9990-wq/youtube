import datetime, json, os, pathlib, random, shutil, socket, subprocess, sys, time
import requests

_old = socket.getaddrinfo
socket.getaddrinfo = lambda *a, **k: [r for r in _old(*a, **k) if r[0] == socket.AF_INET]

MODELO = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
UA = {"User-Agent": "todo-absurdo/1.0"}
CANAL, OUT = pathlib.Path(os.getenv("CANAL", "canal")), pathlib.Path("public")

LUGARES = ["nevado", "montana", "bosque", "linde", "campamento", "oceano", "isla", "playa", "desierto", "rio",
           "selva", "volcan", "cueva", "mina", "ciudad", "ciudad-europa", "ciudad-latina", "calle", "barrio",
           "carretera", "avion", "metro", "biblioteca", "museo", "templo", "teatro", "hospital", "laboratorio",
           "oficina", "oficina-ejecutiva", "sala-juntas", "restaurante", "fabrica", "sala", "recamara", "escalera",
           "pasillo-oscuro", "panteon", "casa-abandonada", "sotano", "puente-rio", "rancho"]
CLIMAS = ["lluvia", "nieve", "tormenta", "niebla", "viento"]
PERSONAJES = ["hombre-flaco", "hombre-bigoton", "hombre-barbon", "hombre-intelectual", "hombre-calvo",
              "hombre-rubio", "mujer-rubia", "mujer-rizada", "mujer-pelirroja", "mujer-canosa", "mujer-ejecutiva"]
ATUENDOS = ["traje", "abrigo", "vestido", "detective", "policia", "militar", "doctor", "enfermera", "cientifico",
            "piloto", "astronauta", "pescador", "turista", "obrero", "bombero", "monje", "sacerdote",
            "granjero", "buzo", "pijama", "rey", "reina", "mecanico", "maestro", "oficinista"]
ACCIONES = ["correr", "caer", "levantar", "escribir", "revisar", "acechar", "susto", "temblar", "alumbrar",
            "mirar-atras", "esconderse", "agacharse", "bailar", "comer", "empujar", "a-dormir", "silencio",
            "cabeza-torcida", "encoger-hombros", "derrota"]
EDADES = ["nino", "joven", "mayor", "anciano"]
ILUMINACION = ["terror", "dramatica", "noir", "contraluz", "suave"]
LUCES = ["linterna", "parpadeo", "relampago", "apagon", "emergencia"]
EXPRESIONES = ["miedo", "sorpresa", "sospecha", "triste", "serio", "pensativo", "cansado", "enojado", "alivio"]
VOZ = {"proveedor": "edge", "voz": "es-ES-AlvaroNeural", "velocidad": "+18%"}
PALABRAS_RANDOM = ["patata", "lavadora", "piano", "semáforo", "tenedor", "escoba", "calcetín", "microondas",
                   "paraguas", "flamenco", "aspiradora", "gamba", "almohada", "bombilla", "sardina", "helado",
                   "cactus", "jirafa", "enchufe", "nevera", "cuchara", "tobogán", "pingüino", "ascensor"]

# Efectos de glitch/deformación disponibles en Morfeo (se aplican como capas y transiciones raras)
GLITCHES = ["fundido", "glitch", "corte", "pixelado", "temblor", "invertir"]
DEFORMACIONES = ["pixelado", "temblor", "glitch", "estiron", "aplastado"]


def lineas(nombre):
    p = pathlib.Path(nombre)
    return [l.strip() for l in p.read_text("utf-8-sig").splitlines() if l.strip()] if p.exists() else []


def elegir_tema():
    hechos = set(lineas("usados.txt"))
    for tema in lineas("temas.txt"):
        if tema in hechos:
            continue
        # Los temas son historias locales absurdas; no hace falta Wikipedia
        return tema, tema + ". " + tema
    sys.exit("No quedan temas: añade más a temas.txt")


def pedir_guion(texto, numero):
    random_word = random.choice(PALABRAS_RANDOM)
    random_word2 = random.choice(PALABRAS_RANDOM)
    prompt = f"""Eres un narrador completamente desquiciado del canal de YouTube Shorts "Todo Absurdo".
Hablas en español de España, GRITANDO como un loco, pero se te entiende perfectamente.
Cada frase es una exageración absurda. La historia tiene lógica interna aunque todo esté deformado.

REGLAS:
- 12 a 16 frases, 45 a 60 segundos. Cada frase, máximo 14 palabras.
- PRIMERA frase: giro irónico que engancha (premisa absurda concreta). Nada de presentaciones ni fechas.
- ÚLTIMA frase: giro irónico final, inesperado pero coherente.
- Palabras aleatorias: mete OBLIGATORIAMENTE "{random_word}" y "{random_word2}" en dos frases distintas,
  de forma natural, como si el narrador las dijera sin querer.
- TODO debe estar deformado/glitcheado: los personajes se estiran, se pixelan, se rompen, gritan.
- Prohibido decir "plot twist", "gira la historia", "lo que no esperabas". El giro se cuenta, no se anuncia.
- Sin gore, sin contenido sexual, sin insultos. La locura es cómica, no violenta.
- Personajes: máximo 4. Todos con expresiones exageradas y acciones raras.
- En 3 frases clave pon un "rotulo" de 1 a 3 palabras en MAYÚSCULAS; en el resto, vacío.

ESTRUCTURA:
1. Gancho: giro irónico absurdo inicial.
2. Desarrollo: cada 3 o 4 frases, el absurdo se intensifica y todo se deforma más.
3. Mitad: pregunta directa al espectador.
4. Palabras aleatorias insertadas.
5. Giro irónico final real (no anunciado).
6. Cierre: duda absurda coherente.

Para cada frase elige lugar 3D de: {", ".join(LUGARES)}. Repítelo mientras la historia siga allí.
REPARTO: máximo 4 personajes.
personaje: {", ".join(PERSONAJES)}
atuendo: {", ".join(ATUENDOS)}
edad: vacío o {", ".join(EDADES)}
accion: vacío o {", ".join(ACCIONES)}
iluminacion: {", ".join(ILUMINACION)}
luz: vacío o {", ".join(LUCES)}
expresion (casi todas las escenas): {", ".join(EXPRESIONES)}
glitch (elige uno para casi todas las escenas, va cambiando): {", ".join(GLITCHES)}
deformacion (elige una para la mayoría de escenas): {", ".join(DEFORMACIONES)}
Casi todas las frases deben tener "quien". Usa "varias": true cuando haya grupo.

Devuelve solo JSON:
{{"reparto": [{{"id": "a", "personaje": "", "atuendo": "", "edad": ""}}],
"frases": [{{"texto": "", "en": "traducción natural al inglés", "expresion": "", "lugar": "",
"clima": "uno de {CLIMAS} o vacío", "quien": "id del reparto o vacío", "varias": false,
"accion": "", "plano": "persona, rostro, terror-zoom o general", "sorpresa": false,
"iluminacion": "", "luz": "", "rotulo": "", "glitch": "", "deformacion": ""}}],
"real": true,
"titulo": "título corto y absurdo para YouTube, máximo 60 caracteres",
"descripcion": "descripción intrigante con hashtags #Shorts #Absurdo #Glitch"}}

HISTORIA BASE:
{texto}"""
    g = gemini(prompt)
    if not g.get("real"):
        return g
    revision = gemini(f"""Revisa este guion absurdo. Mantén el tono de locura, los glitches y los giros irónicos.
Asegúrate de que las palabras aleatorias están insertadas y que el giro final es coherente.
No añadas datos nuevos. Si cambias "texto", actualiza "en". Conserva el formato JSON y el resto de campos.

GUION:
{json.dumps(g, ensure_ascii=False)}

HISTORIA BASE:
{texto}""")
    if len(revision["frases"]) < 8 or not all(f.get("texto") for f in revision["frases"]) or not revision["descripcion"]:
        raise ValueError("Guion incompleto")
    revision["real"] = True
    return revision


def gemini(prompt):
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"].strip()}, timeout=300,
        json={"contents": [{"parts": [{"text": prompt}]}],
              "generationConfig": {"responseMimeType": "application/json"}})
    if not r.ok:
        raise RuntimeError(f"Gemini HTTP {r.status_code}: {r.text[:500]}")
    return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])


def guion(texto, numero):
    for intento in range(5):
        try:
            return pedir_guion(texto, numero)
        except Exception as e:
            print(f"Fallo del guion ({intento + 1}/5): {e}")
            time.sleep(15 * (intento + 1))
    sys.exit("No se pudo generar el guion")


def escribir(g, numero, estilo, extras=True):
    reparto = {p.get("id"): p for p in g.get("reparto", []) if p.get("id")}
    escenas, lugar, anterior = [], "bosque", None
    for f in g["frases"]:
        if f.get("lugar") in LUGARES:
            lugar = f["lugar"]
        amb = {"nombre": lugar, "hora": "noche", "publico": "normal" if f.get("varias") else "vacio"}
        if f.get("clima") in CLIMAS:
            amb["clima"] = f["clima"]
        escena = {"say": f["texto"], "ambiente": amb}

        quien = reparto.get(f.get("quien"))
        if quien:
            persona = {}
            if quien.get("personaje") in PERSONAJES:
                persona["personaje"] = quien["personaje"]
            if extras and quien.get("atuendo") in ATUENDOS:
                persona["atuendo"] = quien["atuendo"]
            if extras and f.get("accion") in ACCIONES:
                persona["accion"] = f["accion"]
            amb["persona"] = persona or True
            escena["plano"] = f["plano"] if f.get("plano") in ("persona", "rostro", "terror-zoom") else "persona"
            if extras and quien.get("edad") in EDADES:
                escena["etapa"] = {"edad": quien["edad"]}
            if extras and f.get("expresion") in EXPRESIONES:
                escena["expresion"] = f["expresion"]
            if extras and f.get("sorpresa"):
                escena["plano"] = "rostro"
        else:
            escena["plano"] = "general"

        if extras:
            escena["iluminacion"] = f["iluminacion"] if f.get("iluminacion") in ILUMINACION else "dramatica"
            if f.get("luz") in LUCES:
                escena["luz"] = f["luz"]
            # Glitches y deformaciones siempre
            escena["glitch"] = f["glitch"] if f.get("glitch") in GLITCHES else random.choice(GLITCHES)
            escena["deformacion"] = f["deformacion"] if f.get("deformacion") in DEFORMACIONES else random.choice(DEFORMACIONES)
            if anterior and anterior != lugar:
                escena["transicion"] = random.choice(GLITCHES)
        if f.get("rotulo"):
            escena["rotulo"] = f["rotulo"]
            escena["rotuloEstilo"] = "expediente"
        if f.get("en"):
            escena["capas"] = [{"tipo": "texto", "texto": f["en"], "x": 540, "y": 1480, "tam": 34,
                                "color": "#D1D5DB", "contorno": 5, "maxAncho": 860, "maxLineas": 2,
                                "mayusculas": False, "entrada": "ninguna"}]
        anterior = lugar
        escenas.append(escena)

    escenas.append({"type": "cta", "pide": "comenta", "palabra": "ABSURDO",
                    "say": f"Expediente absurdo número {numero}. Comenta tu teoría más loca."})
    video = {"estilo": estilo, "fps": 30, "voice": VOZ, "music": "ballad",
             "subtitulos": {"tipo": "terror", "y": 1300}, "scenes": escenas}
    if extras:
        video["nivel"] = "cine"
        video["glitchGlobal"] = True
        video["deformacionGlobal"] = random.choice(DEFORMACIONES)
    (CANAL / "guiones" / "expediente.mjs").write_text(
        "export default " + json.dumps(video, ensure_ascii=False, indent=2) + ";\n", "utf-8")


def renderizar():
    return subprocess.run([shutil.which("npx"), "morfeo", "render", "expediente"], cwd=CANAL).returncode == 0


def main():
    while True:
        tema, texto = elegir_tema()
        numero = len(lineas("usados.txt")) + 1
        print("Tema:", tema)
        g = guion(texto, numero)
        if g.get("real"):
            break
        print("No es real, lo salto:", tema)
        pathlib.Path("usados.txt").write_text("\n".join(lineas("usados.txt") + [tema]) + "\n", "utf-8")

    for estilo, extras in (("terror", True), ("historia", True), ("terror", False)):
        escribir(g, numero, estilo, extras)
        if renderizar():
            break
        print(f"Falló ({estilo}, extras={extras}): copia el error de arriba")
    else:
        sys.exit("Morfeo no pudo renderizar")

    videos = sorted((CANAL / "salida").glob("*.mp4"), key=lambda p: p.stat().st_mtime)
    if not videos:
        sys.exit("No hay ningún mp4 en canal/salida")
    OUT.mkdir(exist_ok=True)
    nombre = f"{datetime.datetime.now():%Y-%m-%d-%H%M}.mp4"
    shutil.copy(videos[-1], OUT / nombre)
    meta = {
        "tema": tema,
        "archivo": nombre,
        "titulo": g.get("titulo", "Expediente Absurdo"),
        "descripcion": g["descripcion"]
    }
    pathlib.Path("meta.json").write_text(json.dumps(meta, ensure_ascii=False), "utf-8")
    pathlib.Path("usados.txt").write_text("\n".join(lineas("usados.txt") + [tema]) + "\n", "utf-8")


if __name__ == "__main__":
    main()
