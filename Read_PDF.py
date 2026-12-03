from pathlib import Path
import configparser
import sys
import pdfplumber

carpeta_script = Path(__file__).parent
ruta_config = carpeta_script / "config.ini"

if not ruta_config.exists():
    print(f"Error: No se encontró el archivo de configuración en {ruta_config}. Asegúrese de que el archivo 'config.ini' esté presente en el mismo directorio que este script.")
    sys.exit(1)

config = configparser.ConfigParser()
config.read(ruta_config, encoding="utf-8")

carpeta_entrada = Path(config["rutas"]["entrada"])
carpeta_procesados = Path(config["rutas"]["procesados"])
carpeta_revisar = Path(config["rutas"]["revisar"])
salida_excel = Path(config["rutas"]["salida_excel"])
tolerancia = float(config["general"]["tolerancia_validacion"])

if not carpeta_entrada.exists():
    try:
        carpeta_entrada.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"Error al crear la carpeta de entrada:{carpeta_entrada}: {e}")
        sys.exit(1)
    print(f"La carpeta de entrada no existía y se creo en: {carpeta_entrada}.")
    print("Por favor, coloque los archivos PDF en la carpeta de entrada y ejecute el script nuevamente.")
    
carpetas = [carpeta_procesados, carpeta_revisar, salida_excel.parent]
for carpeta in carpetas:
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"Error al crear la carpeta {carpeta}: {e}")
        sys.exit(1)
    

for archivo in carpeta_entrada.glob("*.pdf"):
    try:
        with pdfplumber.open(archivo) as pdf:
            print(f"Procesando archivo: {archivo.name}")
            texto = pdf.pages[0].extract_text()
            print(f"Texto extraído del archivo {archivo.name}:\n{texto}\n")
    except Exception as e:
        print(f"Error al procesar el archivo {archivo.name}: {e}")
        continue