from pathlib import Path
import configparser
import sys
import pdfplumber
import shutil
import datetime

# read configuration from config.ini
carpeta_script = Path(__file__).parent
ruta_config = carpeta_script / "config.ini"

# Check if the configuration file exists
if not ruta_config.exists():
    print(f"Error: No se encontró el archivo de configuración en {ruta_config}. Asegúrese de que el archivo 'config.ini' esté presente en el mismo directorio que este script.")
    sys.exit(1)

config = configparser.ConfigParser()
config.read(ruta_config, encoding="utf-8")

# Define paths based on the configuration
carpeta_entrada = Path(config["rutas"]["entrada"])
carpeta_procesados = Path(config["rutas"]["procesados"])
carpeta_revisar = Path(config["rutas"]["revisar"])
salida_excel = Path(config["rutas"]["salida_excel"])
tolerancia = float(config["general"]["tolerancia_validacion"])

# Validate that the input folder exists, if not, create it and exit the script
if not carpeta_entrada.exists():
    try:
        carpeta_entrada.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"Error al crear la carpeta de entrada:{carpeta_entrada}: {e}")
        sys.exit(1)
    print(f"La carpeta de entrada no existía y se creo en: {carpeta_entrada}.")
    print("Por favor, coloque los archivos PDF en la carpeta de entrada y ejecute el script nuevamente.")
    sys.exit(0)

# Create the output folders if they don't exist    
carpetas = [carpeta_procesados, carpeta_revisar, salida_excel.parent]
for carpeta in carpetas:
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        print(f"Error al crear la carpeta {carpeta}: {e}")
        sys.exit(1)
    

encontrados = 0
no_encontrados = 0
errores = 0

# Prompt the user for the model to search for in the PDF files
modelo = input("Ingrese el modelo del articulo a cotizar (por ejemplo, 'ABC123'): ").strip()
if not modelo:
    print("Error: No se ingresó ningún modelo. Por favor, ejecute el script nuevamente e ingrese un modelo válido.")
    sys.exit(1)
            
# Process each PDF file in the input folder
for archivo in carpeta_entrada.glob("*.pdf"):
    destino = None
    try:
        with pdfplumber.open(archivo) as pdf:
            print(f"Procesando archivo: {archivo.name}")
            #texto = pdf.pages[0].extract_text()
            texto = ""
            for pagina in pdf.pages:
                texto += pagina.extract_text() or ""
            encontrado = False
            for palabra in texto.split():
                if palabra == modelo:
                    encontrado = True
                    break
            if encontrado:
                print(f"El modelo '{modelo}' fue encontrado en el archivo {archivo.name}.")
                print(f"Texto extraído del archivo {archivo.name}:\n{texto}\n")
                destino = carpeta_procesados
                encontrados += 1
            else:
                print(f"El modelo '{modelo}' NO fue encontrado en el archivo {archivo.name}.")
                no_encontrados += 1
    except Exception as e:
        print(f"Error al procesar el archivo {archivo.name}: {e}")
        destino = carpeta_revisar
        errores += 1
    if destino is not None:
        ruta_destino = destino / archivo.name
        if ruta_destino.exists():
            marca = datetime.now().strftime("%Y%m%d_%H%M%S")
            ruta_destino = destino / f"{archivo.stem}_{marca}{archivo.suffix}"
            print(f"El archivo {archivo.name} ya existe en el destino; se guardara como {ruta_destino.name} para evitar sobrescribir.")
        try:
            shutil.move(str(archivo), str(ruta_destino))
            print(f"Archivo {archivo.name} movido a: {destino}")
        except Exception as e:
            print(f"No se pudo mover {archivo.name} a {destino}: {e}")
total = encontrados + no_encontrados + errores
if total == 0:
    print("No se encontraron archivos PDF en la carpeta de entrada.")
    sys.exit(0)
    
# Print the summary of the process
print(f"\n=========== RESUMEN DEL PROCESO ===========")
print(f"Modelo buscado: {modelo}")
print(f"PDFs revisados: {total}")
print(f"✓ Archivos encontrados (movidos a procesados): {encontrados}")
print(f"✗ Archivos sin el modelo (siguen en la carpeta de entrada): {no_encontrados}")
print(f"◬ Archivos con errores (movidos a revisar): {errores}")