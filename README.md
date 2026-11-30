<p align="center">
  <img src="imagenes/00_portada.png" alt="APC 12x6E en OpenFOAM 12" width="100%">
</p>

<h1 align="center">APC 12×6E en OpenFOAM 12</h1>
<p align="center">
  Reconstrucción de una hélice comercial para dron con datos públicos,<br>
  simulación CFD en estático (hover) y validación con datos del túnel de viento de la Universidad de Illinois (UIUC)
</p>

<p align="center">
  <img src="https://img.shields.io/badge/OpenFOAM-12-1f6feb">
  <img src="https://img.shields.io/badge/solver-incompressibleFluid%20(SIMPLE)-2ea043">
  <img src="https://img.shields.io/badge/turbulencia-k--%CF%89%20SST-8957e5">
  <img src="https://img.shields.io/badge/rotaci%C3%B3n-MRF-d29922">
</p>

---

## Qué hice

1. **Reconstruí la geometría** de la APC 12×6E (Ø 304,8 mm) a partir de la tabla técnica que publica el fabricante. La tabla tiene cuerda, torsión, espesor, sweep y rake en 51 estaciones, con perfiles E63 → NACA 4412. El resultado es un STL cerrado, listo para mallar.
2. **Armé el caso en OpenFOAM 12.** Es un caso estacionario con MRF, k-ω SST y fronteras abiertas de arrastre (entrainment) para simular la hélice en estático a 5000 rpm.
3. **Comparé empuje y potencia** con el ensayo de túnel de viento de UIUC y con la predicción del propio fabricante.
4. **Repetí el mismo método, sin tocar nada más que el STL,** en otras dos hélices (12×8E y 11×5.5E) para comprobar que el resultado es consistente.

<p align="center">
  <img src="imagenes/01_helice_render.png" alt="Geometría reconstruida" width="90%">
</p>

## Resultados

<p align="center">
  <img src="imagenes/02_validacion_empuje_potencia.png" alt="Validación de empuje y potencia" width="100%">
</p>

**APC 12×6E, estático, 5000 rpm**

| | Empuje T [N] | Potencia P [W] | CT | CP |
|---|---|---|---|---|
| Ensayo UIUC (Vol. 4, 2022) | 7,37 | 59,1 | 0,1025 | 0,0324 |
| Predicción APC | 6,65 | 59,4 | 0,0924 | 0,0325 |
| **CFD OpenFOAM 12** | **5,84** | **58,2** | **0,0812** | **0,0319** |
| CFD vs ensayo | −20,7 % | **−1,6 %** | | |

<p align="center">
  <img src="imagenes/03_tres_helices.png" alt="Comparación de tres hélices" width="100%">
</p>

**Las tres hélices, con el mismo método**

| Hélice | CT CFD | CT UIUC | CP CFD vs UIUC | CT CFD / CT APC |
|---|---|---|---|---|
| 12×6E | 0,0812 | 0,1025 (Vol. 4, 2022) | −1,6 % | 0,879 |
| 12×8E (detenido en la it. 662) | 0,0939 | 0,1178 (Vol. 4, 2022) | +4,8 % | 0,869 |
| 11×5.5E | 0,0844 | 0,0873 (Vol. 1, 2005–08) | +8,8 % | 0,877 |

### Lectura de los resultados

- **La potencia coincide con el ensayo**, dentro de un 2 % en la 12×6E. Es decir, el par aerodinámico está bien capturado.
- **El empuje queda bajo el ensayo moderno de UIUC.** Ojo, que la propia predicción de APC también queda un 10 % bajo ese mismo ensayo.
- **El CFD es consistente:** en las tres hélices da el mismo 0,87–0,88 × la predicción del fabricante. Es un sesgo sistemático, no ruido.
- **Hay que elegir bien la referencia.** La 11×5.5E parece coincidir (−3 %), pero se compara con una campaña de 2005–08 hecha con la hélice de diseño anterior. Las campañas de UIUC difieren cerca de un 20 % entre sí respecto de la predicción de APC.

### Diagnóstico de la diferencia de empuje

- **Descartado:** probé número de celdas, capas, y⁺, tolerancias, tamaño de dominio y reinicios, y nada de eso explica la diferencia. Además audité la geometría contra la tabla del fabricante.
- **Flujo de entrada:** el ángulo de ataque efectivo, extraído del CFD por anillos, coincide con la teoría de elemento de pala en la zona media de la pala (diferencia de −1,3° a +0,4°).
- **La sección rinde menos sustentación:** la pala 3D da Cl ≈ 0,83 a 5,7°. Un ensayo 2D del mismo perfil (Re ≈ 78 000) baja hacia ese valor al refinar la malla.
- **Sospecha principal:** el modelo totalmente turbulento a bajo Reynolds. El siguiente paso es un modelo de transición (`kOmegaSSTLM`) y una prueba de sensibilidad a la turbulencia ambiente.

<p align="center">
  <img src="imagenes/07_seccion_2D_vs_3D.png" alt="Sección 2D vs pala 3D" width="80%">
</p>

<p align="center">
  <img src="imagenes/06_campo_velocidad.png" alt="Campo de velocidad" width="60%">
</p>

## El caso

| | |
|---|---|
| Solver | `foamRun -solver incompressibleFluid`, estacionario (SIMPLEC) |
| Rotación | MRF, zona cilíndrica R = 170 mm, z de −25 a +35 mm, 5000 rpm alrededor de +z |
| Turbulencia | k-ω SST con ley de pared de Spalding (`nutUSpaldingWallFunction`) |
| Fronteras | `entrainmentPressure` + `pressureInletOutletVelocity` (aire en reposo) |
| Dominio | x, y ±0,9 m; z de −1,8 a +0,9 m (estela hacia −z) |
| Malla | snappyHexMesh, base 0,1 m. Superficie de la pala a 0,39 mm con 6 capas (primera de 30 µm). Unas 1,29 M celdas |
| Protocolo | 200 it con `upwind` y luego `linearUpwindV` hasta la it. 1000. Promedio en las it. 701–1000; criterio de deriva < 0,5 % entre 701–850 y 851–1000 |
| Coeficientes | CT = T/(ρ n² D⁴) · CP = 2πQ/(ρ n² D⁵) · FM = √(2/π)·CT^1,5/CP (misma definición que UIUC) |

<p align="center">
  <img src="imagenes/05_malla_superficie.png" alt="Malla de superficie" width="90%">
</p>

<p align="center">
  <img src="imagenes/04_convergencia.png" alt="Convergencia" width="90%">
</p>

## Cómo reproducirlo

**Requisitos:** OpenFOAM 12 (openfoam.org) en Linux o WSL, y Python 3. Con 8 núcleos, el mallado toma ~11 min en serie y la simulación ~70 min.

> La ruta del caso **no debe tener espacios**: OpenFOAM falla con ellas.

### Paso a paso

```bash
source /opt/openfoam12/etc/bashrc
cd caso/apc12x6E_hover

# 1. Malla
blockMesh
surfaceFeatures
snappyHexMesh -overwrite
rm -f 0/cellLevel 0/pointLevel 0/nSurfaceLayers 0/thickness 0/thicknessFraction
checkMesh -allGeometry -allTopology          # revisa que no haya errores graves

# 2. Descomposición (ajusta el número de núcleos)
foamDictionary system/decomposeParDict -entry numberOfSubdomains -set 6
decomposePar -force

# 3. Etapa 1: 200 iteraciones con upwind (arranque robusto)
cp system/fvSchemes.stage1 system/fvSchemes
foamDictionary system/controlDict -entry endTime -set 200
foamDictionary system/controlDict -entry writeInterval -set 200
mpirun -np 6 foamRun -parallel | tee log.stage1

# 4. Etapa 2: linearUpwindV hasta la iteración 1000
cp system/fvSchemes.stage2 system/fvSchemes
foamDictionary system/controlDict -entry endTime -set 1000
foamDictionary system/controlDict -entry writeInterval -set 500
mpirun -np 6 foamRun -parallel | tee log.stage2
reconstructPar -latestTime

# 5. Resultados: T, Q, CT, CP, FM, convergencia y comparación con UIUC/APC
python3 ../../scripts/coeficientes.py postProcessing/forces --D 0.3048 --rpm 5000 --prop 12x6E
```

Para hacerlo todo de una vez: `./Allrun 6`. Para limpiar el caso: `./Allclean`.

### Otras hélices

Cambia solo la geometría y vuelve a correr:

```bash
cp ../../geometria/apc_12x8E.stl constant/geometry/propeller.stl      # 12x8E
python3 ../../scripts/coeficientes.py postProcessing/forces --D 0.3048 --prop 12x8E

cp ../../geometria/apc_11x5.5E.stl constant/geometry/propeller.stl    # 11x5.5E
python3 ../../scripts/coeficientes.py postProcessing/forces --D 0.2794 --prop 11x5.5E
```

### Resultado esperado (12×6E)

```
T  = 5.842 N      Q  = 0.1111 N.m   P = 58.2 W
CT = 0.0812     CP = 0.0319     FM = 0.580
drift T -0.03 %  Q -0.04 %  -> converged
vs UIUC: CT -20.7 %   CP -1.6 %
vs APC : CT -12.1 %   CP -2.0 %
```

## Estructura

```
caso/apc12x6E_hover/        caso OpenFOAM 12 completo (0/, constant/, system/, Allrun, Allclean)
geometria/                  STL de las tres hélices (12x6E, 12x8E, 11x5.5E)
scripts/coeficientes.py     empuje, par, CT, CP, FM, convergencia y comparación
datos/referencias_5000rpm.csv   valores de referencia UIUC y APC a 5000 rpm
imagenes/                   figuras de este README
```

## Próximos pasos

- Modelo de transición `kOmegaSSTLM` y sensibilidad a la turbulencia ambiente.
- Simulación transitoria con malla rotante no conforme (NCC) para ver la estela real y para una animación 3D.

## Referencias

- UIUC Propeller Data Site, Universidad de Illinois en Urbana-Champaign: https://m-selig.ae.illinois.edu/props/propDB.html
- Dantsker, O. D., Caccamo, M., Deters, R. W. y Selig, M. S., *Performance Testing of APC Electric Fixed-Blade UAV Propellers*, AIAA AVIATION 2022, AIAA 2022-4020.
- Brandt, J. B. y Selig, M. S., *Propeller Performance Data at Low Reynolds Numbers*, AIAA 2011-1255.
- APC Propellers, datos técnicos de la 12×6E (archivo de geometría y de rendimiento): https://www.apcprop.com
- OpenFOAM 12, The OpenFOAM Foundation: https://openfoam.org

---

<p align="center">
  <b>Reinaldo J. Betancourt C.</b> · Ingeniero mecánico
</p>
