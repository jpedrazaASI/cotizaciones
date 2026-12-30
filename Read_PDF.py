from pathlib import Path
import configparser
import sys
import pdfplumber
import shutil
from datetime import datetime
import re 

# Function to extract monetary amounts from a line of text
def extraer_montos(linea):
    patron = r"\$\s*([\d,\s]*\d\.\d{2})"
    textos = re.findall(patron, linea)
    montos = []
    for t in textos:
        monto = float(t.replace(",", "").replace(" ", ""))
        montos.append(monto)
    return montos

# Function to extract total amount from a line of text (if needed)
def extraer_total(texto):
    linea_total = None
    for linea in texto.splitlines():
        if "TOTAL" in linea.upper() and "SUB" not in linea.upper():
            linea_total = linea
    if linea_total is None:
        return None
    montos = extraer_montos(linea_total)
    if montos:
        return montos[-1]
    return None
# Extract the provider's domain from the text, excluding own domains
def extraer_proveedor(texto, dominios_propios):
    correos = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', texto)
    for correo in correos:
        proveedor = extraer_dominio(correo)
        if proveedor not in dominios_propios and proveedor is not None:
            return proveedor
    return None

# Function to extract the domain from an email address
def extraer_dominio(email):
    if "@" in email:
        return email.split("@")[1].lower()
    return None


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
dominios = config["dominios"]["dominios_propios"]

dominios_propios = []
for d in dominios.split(","):
    dominios_propios.append(d.strip().lower())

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
                texto += (pagina.extract_text() or "")+"\n"
            linea_modelo = None
            for linea in texto.splitlines():
                if modelo in linea.split():
                    linea_modelo = linea
                    break
            if linea_modelo is not None:
                print(f"El modelo '{modelo}' fue encontrado en el archivo {archivo.name}.")
                print(f"Línea del modelo: {linea_modelo}")
                #print(f"Texto extraído del archivo {archivo.name}:\n{texto}\n") # (Descomentar para depuración) muestra el texto completo extraído del PDF
                destino = carpeta_procesados
                encontrados += 1
                montos = extraer_montos(linea_modelo)
                total_iva = extraer_total(texto)
                proveedor = extraer_proveedor(texto, dominios_propios)
                if proveedor:
                    print(f"Proveedor encontrado: {proveedor}")
                else:
                    print("No se encontró un proveedor válido en el texto del PDF.")
                print(f"Total con IVA: {total_iva}")
                if montos:
                    print(f"Montos encontrados en la línea: {montos}")
                else:
                    print("No se encontraron montos en la línea del modelo.")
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