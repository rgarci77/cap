import os
import re
import sys

import arcpy
from arcpy.sa import *

reload(sys)

sys.setdefaultencoding('utf-8')

if not arcpy.GetParameterAsText(0) or "jupyter" in arcpy.GetParameterAsText(0).lower():
    print("--- EJECUTANDO MODO DESARROLLO EN VS CODE ---")
    infmasactual = r"D:\Pastos\CAP2023_Lidar3\RASTERS_CSP"

else:
    print("--- EJECUTANDO MODO TOOLBOX ARCMAP ---")
    infmasactual = arcpy.GetParameterAsText(0)


def _es_carpeta_provincia(nombre):
    nombre = nombre.lower()
    return nombre.startswith("prov") and nombre[4:].isdigit()


def leer_geodatabases_infmasactual(ruta_base):
    ruta_raster_cap = os.path.join(ruta_base, "raster_cap")
    if not os.path.isdir(ruta_raster_cap):
        mensaje = "No existe la carpeta raster_cap en la ruta indicada: " + ruta_raster_cap
        arcpy.AddError(mensaje)
        raise RuntimeError(mensaje)

    geodatabases = []
    for carpeta_provincia in sorted(os.listdir(ruta_raster_cap)):
        if not _es_carpeta_provincia(carpeta_provincia):
            continue

        ruta_carpeta_provincia = os.path.join(ruta_raster_cap, carpeta_provincia)
        if not os.path.isdir(ruta_carpeta_provincia):
            continue

        nombre_gdb = carpeta_provincia + ".gdb"
        ruta_gdb = os.path.join(ruta_carpeta_provincia, nombre_gdb)
        if not arcpy.Exists(ruta_gdb):
            arcpy.AddWarning(
                "No existe la geodatabase esperada para {}: {}".format(
                    carpeta_provincia, ruta_gdb
                )
            )
            continue

        geodatabases.append((carpeta_provincia, ruta_gdb))

    if not geodatabases:
        mensaje = "No se encontraron geodatabases provNN.gdb en: " + ruta_raster_cap
        arcpy.AddError(mensaje)
        raise RuntimeError(mensaje)

    catalogo = {}
    for carpeta_provincia, ruta_gdb in geodatabases:
        arcpy.env.workspace = ruta_gdb

        clases = arcpy.ListFeatureClasses() or []
        datasets = arcpy.ListDatasets("", "Feature") or []
        for dataset in datasets:
            clases_dataset = arcpy.ListFeatureClasses("", "", dataset) or []
            clases.extend(
                [os.path.join(dataset, clase) for clase in clases_dataset]
            )

        rasters_leidos = arcpy.ListRasters() or []
        tablas = arcpy.ListTables() or []
        patron_raster_temporal = re.compile(r"_M\d+$", re.IGNORECASE)
        rasters_a_eliminar = [
            raster
            for raster in rasters_leidos
            if patron_raster_temporal.search(raster)
        ]

        for raster in rasters_a_eliminar:
            ruta_raster = os.path.join(ruta_gdb, raster)
            arcpy.Delete_management(ruta_raster)
            if arcpy.Exists(ruta_raster):
                mensaje = "No se pudo eliminar el raster: " + ruta_raster
                arcpy.AddError(mensaje)
                raise RuntimeError(mensaje)

        rasters = arcpy.ListRasters() or []

        catalogo[carpeta_provincia] = {
            "geodatabase": ruta_gdb,
            "feature_classes": clases,
            "rasters": rasters,
            "tables": tablas,
            "deleted_rasters": rasters_a_eliminar,
        }
        arcpy.AddMessage("=" * 72)
        arcpy.AddMessage("GDB leida: " + ruta_gdb)
        arcpy.AddMessage("Rasters leidos: {}".format(len(rasters_leidos)))
        arcpy.AddMessage("Rasters eliminados:")
        if rasters_a_eliminar:
            for raster in rasters_a_eliminar:
                arcpy.AddMessage("  - " + raster)
        else:
            arcpy.AddMessage("  (ninguno)")

    return catalogo


# Para que machaque si existen
arcpy.env.overwriteOutput = True

# Catálogo indexado por carpeta de provincia, por ejemplo:
# contenido_gdbs["prov01"]["rasters"]
contenido_gdbs = leer_geodatabases_infmasactual(infmasactual)
geodatabases_infmasactual = [
    datos["geodatabase"] for datos in contenido_gdbs.values()
]
