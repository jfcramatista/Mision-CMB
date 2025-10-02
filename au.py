import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import re
import time
import os
import unicodedata # Para limpiar caracteres especiales en nombres de archivo

# --- CONFIGURACIÓN GLOBAL ---
url_base_actas = "https://concejodebello.gov.co/tema/normatividad/actas"
base_dominio = "https://concejodebello.gov.co"

# Límite máximo de páginas a procesar del listado de actas.
# Para esta misión, nos enfocamos en las páginas 1 y 2.
MAX_PAGINAS_A_PROCESAR = 2 

# Lista para guardar todas las actas encontradas de todas las páginas
todas_las_actas = []
pagina_actual_numero = 1

print(f"Iniciando el explorador silencioso para visitar: {url_base_actas}")

# --- FUNCIONES AUXILIARES ---

def manejar_cookies_popup(page, timeout=7000):
    """
    Función auxiliar para detectar y hacer clic en el botón 'Aceptar'
    de un pop-up de cookies, esperando a que desaparezca.
    """
    try:
        cookie_modal_locator = page.locator("nosune-shared-alert-cookies").or_(
                                 page.locator('div[role="dialog"]')).or_(
                                 page.locator('div.modal-wrap'))

        if cookie_modal_locator.is_visible(timeout=timeout): 
            print("    Pop-up de cookies detectado.")
            
            accept_button_locator = page.locator("button:has-text('Aceptar')").or_(
                                    page.locator("button:has-text('Entendido')"))

            if accept_button_locator.is_visible(timeout=2000):
                print("    Haciendo clic en aceptar/entendido.")
                accept_button_locator.click(force=True)
                cookie_modal_locator.wait_for(state='hidden', timeout=10000) 
                page.wait_for_load_state('networkidle', timeout=10000)
                time.sleep(1)
                print("    Pop-up de cookies aceptado/cerrado con éxito.")
                return True
        return False
    except PlaywrightTimeoutError:
        print("    AVISO: Pop-up de cookies no apareció o no se pudo cerrar en el tiempo esperado.")
        return False
    except Exception as e:
        print(f"    AVISO: Error inesperado al intentar manejar el pop-up de cookies: {e}")
        return False

# --- PROCESO PRINCIPAL DE RECOLECCIÓN ---

try:
    with sync_playwright() as p:
        # Usamos un navegador en modo headless (sin interfaz gráfica) porque solo recolectaremos URLs.
        browser = p.chromium.launch(headless=True) 
        page = browser.new_page()

        # Cargar la página principal y esperar su estabilidad
        page.goto(url_base_actas, wait_until='networkidle', timeout=30000)
        page.wait_for_selector('div.norm-row', state='visible', timeout=15000)

        # Manejar pop-up de cookies en la página principal (si aparece)
        manejar_cookies_popup(page, timeout=5000)

        # Bucle para recorrer las páginas y recolectar URLs
        while True:
            # Condición de parada por número máximo de páginas
            if pagina_actual_numero > MAX_PAGINAS_A_PROCESAR:
                print(f"Alcanzado el límite de {MAX_PAGINAS_A_PROCESAR} páginas a procesar. Deteniendo paginación.")
                break

            print(f"\n--- Identificando Actas en Página: {pagina_actual_numero} ---")

            try:
                # Asegurar que los contenedores de actas estén visibles antes de obtener el HTML
                page.wait_for_selector('div.norm-row', state='visible', timeout=10000)
            except PlaywrightTimeoutError:
                print(f"AVISO: No se encontraron contenedores de actas visibles en la Página {pagina_actual_numero} después de la espera.")
                break

            html_content = page.content()
            soup = BeautifulSoup(html_content, 'html.parser')

            contenedores_actas = soup.find_all('div', class_='norm-row')

            if not contenedores_actas:
                print(f"AVISO: No se encontraron contenedores de actas en la Página {pagina_actual_numero}. Terminando paginación.")
                break
            
            actas_en_pagina = 0
            for i, contenedor in enumerate(contenedores_actas):
                div_texto_acta = contenedor.find('div', class_='norm-wTxt')
                if div_texto_acta:
                    enlace_acta_tag = div_texto_acta.find('a', class_='norm__name')
                    if enlace_acta_tag:
                        titulo_acta = enlace_acta_tag.text.strip()
                        ruta_relativa_acta = enlace_acta_tag.get('href')
                        
                        if ruta_relativa_acta and ruta_relativa_acta.startswith('/'):
                            url_completa_acta = urljoin(base_dominio, ruta_relativa_acta)
                            todas_las_actas.append({"titulo": titulo_acta, "url": url_completa_acta})
                            actas_en_pagina += 1
                        else:
                            print(f"    AVISO: Acta {i+1} - Enlace inválido para {titulo_acta}: {ruta_relativa_acta}")
            
            print(f"Se identificaron {actas_en_pagina} actas en esta página.")

            siguiente_btn_locator = page.locator('a.limits', has_text='Siguiente')

            # Si hemos procesado el número máximo de páginas, no necesitamos hacer clic en 'Siguiente'
            if pagina_actual_numero == MAX_PAGINAS_A_PROCESAR:
                print("Límite de páginas alcanzado, no se buscará la siguiente página.")
                break

            if siguiente_btn_locator.is_visible(timeout=5000) and siguiente_btn_locator.is_enabled():
                print("Haciendo clic en 'Siguiente'...")
                try:
                    manejar_cookies_popup(page, timeout=3000)
                    siguiente_btn_locator.click(timeout=15000, force=True)
                    page.wait_for_load_state('networkidle', timeout=20000)
                    page.wait_for_selector('div.norm-row', state='visible', timeout=30000)
                    time.sleep(3) # Pausa para asegurar la carga completa
                except PlaywrightTimeoutError:
                    print("    AVISO: El clic en 'Siguiente' o la carga de la siguiente página excedió el tiempo límite.")
                    break
                
                pagina_actual_numero += 1
            else:
                print("Botón 'Siguiente' no encontrado o no está habilitado. Fin de la paginación.")
                break

        browser.close()

except PlaywrightTimeoutError as e:
    print(f"Error: Una operación de Playwright excedió el tiempo límite. {e}")
except Exception as e:
    print(f"Ocurrió un error inesperado durante la recolección: {e}")


# --- RESUMEN FINAL ---
if todas_las_actas:
    print(f"\n--- Resumen de todas las actas identificadas ({len(todas_las_actas)} en total) ---")
    for i, acta in enumerate(todas_las_actas):
        print(f"  {i+1}. Título: {acta['titulo']}")
        print(f"     URL: {acta['url']}\n")
else:
    print("\nNo se pudo identificar ninguna acta.")

print("Proceso de identificación de actas finalizado.")