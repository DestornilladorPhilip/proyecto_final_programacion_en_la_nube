import os
from pathlib import Path
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
from fastapi import FastAPI, HTTPException 
import pandas as pd
from typing import Optional
from pydantic import BaseModel, Field
from typing import Optional, Literal
import hashlib
from pathlib import Path
# Leer el archivo que será la db
usuarios_db = []
BASE_DIR = Path(__file__).resolve().parent
db = pd.read_csv(BASE_DIR / "polizas_actuaria.csv")#intento de resolver de la IA
#Creamos la app
app=FastAPI()

#Endpoint raiz de saludo, metodo GET
@app.get("/")
def saludo():
    return{"mensaje":"bienvenido a mi proyecto final de computo en la nube"}
###########################3
@app.get("/polizas")
def mostrar_db():
    return db.to_dict()
@app.get("/poliza/")
def hallar_poliza(id:int):
    fila = db[db["id"]==id].to_dict()
    return fila
@app.get("/polizas_por/{estado}")
def polizas_por_estado(estado):
    filtradas=db[db["estado"]==estado]
    if filtradas.empty:
        raise(HTTPException(status_code=404, detail="Estado no encontrado"))
    else:
        return filtradas.to_dict(orient="records")
@app.get("/tipo_seguro")
def tipo_seguro(tipo_seguro):
    filtradas=db[db["tipo_seguro"]==tipo_seguro]
    if filtradas.empty:
        raise(HTTPException(status_code=404, detail="Tipo de seguro no encontrado"))
    else:
        return filtradas.to_dict(orient="records")
@app.get("/filtro_rango_edades")
def filtro_rango_edades(edad_menor:int,edad_mayor:int):
    filtradas=db[(db["edad"]>=edad_menor)&(db["edad"]<=edad_mayor)]
    if filtradas.empty:
        raise(HTTPException(status_code=404, detail="No existe nadie en el rango de edad indicado"))
    else:
        return filtradas.to_dict(orient="records")
#########################4
class PolizaCreate(BaseModel):
    cliente_id: int = Field(gt=0)
    edad: int = Field(ge=18, le=100)
    sexo: Literal["M", "F"]
    estado: str = Field(min_length=2)
    tipo_seguro: Literal["Auto", "Vida", "Hogar", "Gastos Médicos"]
    prima_anual: float = Field(gt=0)
    suma_asegurada: float = Field(gt=0)
    ingreso_anual: float = Field(default=0.0, ge=0)
    siniestros: int = Field(default=0, ge=0)
class PolizaUpdate(BaseModel):
    cliente_id: Optional[int] = Field(default=None, gt=0)
    edad: Optional[int] = Field(default=None, ge=18, le=100)
    sexo: Optional[Literal["M", "F"]] = None
    estado: Optional[str] = Field(default=None, min_length=2)
    tipo_seguro: Optional[Literal["Auto", "Vida", "Hogar", "Gastos Médicos"]] = None
    prima_anual: Optional[float] = Field(default=None, gt=0)
    suma_asegurada: Optional[float] = Field(default=None, gt=0)
    ingreso_anual: Optional[float] = Field(default=None, ge=0)
    siniestros: Optional[int] = Field(default=None, ge=0)
class UsuarioCreate(BaseModel):
    username: str = Field(min_length=3)
    password: str = Field(min_length=4)
class UsuarioLogin(BaseModel):
    username: str
    password: str
#########################5
@app.post("/polizas", status_code=201)
def crear_poliza(poliza: PolizaCreate):
    global db
    nuevo_id = int(db["id"].max()) + 1 if not db.empty else 1
    nueva_fila = {"id": nuevo_id, **poliza.model_dump()}
    db = pd.concat([db, pd.DataFrame([nueva_fila])], ignore_index=True)
    return {"mensaje": "Póliza creada exitosamente", "poliza": nueva_fila}
#########################6
@app.put("/polizas/{id}")
def reemplazar_poliza(id: int, poliza: PolizaCreate):
    global db
    indices = db.index[db["id"] == id].tolist()
    if not indices:
        raise HTTPException(status_code=404, detail="Póliza no encontrada")
    idx = indices[0]
    datos_actualizados = {"id": id, **poliza.model_dump()}
    for columna, valor in datos_actualizados.items():
        db.at[idx, columna] = valor
    return {"mensaje": "Póliza reemplazada exitosamente", "poliza": datos_actualizados}
#########################7
@app.patch("/polizas/{id}")
def actualizar_poliza_parcial(id: int, poliza: PolizaUpdate):
    global db
    indices = db.index[db["id"] == id].tolist()
    if not indices:
        raise HTTPException(status_code=404, detail="Póliza no encontrada")
    idx = indices[0]
    cambios = poliza.model_dump(exclude_unset=True)
    if not cambios:
        raise HTTPException(status_code=400, detail="No se enviaron campos para actualizar")
    for columna, valor in cambios.items():
        db.at[idx, columna] = valor
    poliza_actualizada = db.loc[idx].to_dict()
    return {"mensaje": "Póliza actualizada parcialmente", "poliza": poliza_actualizada}
#########################8
@app.delete("/polizas/{id}")
def eliminar_poliza(id: int):
    global db
    if db[db["id"] == id].empty:
        raise HTTPException(status_code=404, detail="Póliza no encontrada")
    db = db[db["id"] != id].reset_index(drop=True)
    return {"mensaje": f"Póliza con id {id} eliminada correctamente"}
#########################9
def encriptar_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

@app.post("/usuarios/registro", status_code=201)
def registrar_usuario(usuario: UsuarioCreate):
    for u in usuarios_db:
        if u["username"] == usuario.username:
            raise HTTPException(status_code=400, detail="El nombre de usuario ya existe")
    nuevo_usuario = {
        "username": usuario.username,
        "password_hash": encriptar_password(usuario.password)
    }
    usuarios_db.append(nuevo_usuario)
    return {"mensaje": "Usuario registrado correctamente", "username": usuario.username}
@app.post("/usuarios/login")
def login_usuario(credenciales: UsuarioLogin):
    hash_ingresado = encriptar_password(credenciales.password)
    for u in usuarios_db:
        if u["username"] == credenciales.username and u["password_hash"] == hash_ingresado:
            return {"mensaje": f"Inicio de sesión exitoso. Bienvenido, {credenciales.username}"}
    raise HTTPException(status_code=401, detail="Usuario o contraseña incorrectos")
##########################10
@app.get("/prima_por_tipo_seguro")
def prima_x_tipo_seg():
    resultado=db.groupby("tipo_seguro")["prima_anual"].mean()
    return resultado.to_dict()
@app.get("/cantidad_de_poliza_por_tipo_seguro")
def filtrar_por_estado():
    resultado=db.groupby("tipo_seguro").size()
    return resultado.to_dict()
@app.get("/siniestro_por_tipo_seguro")
def siniestro_por_tipo_seguro():
    resultado=db.groupby("tipo_seguro")["siniestros"].sum()
    return resultado.to_dict()
@app.get("/filtrar_por_estado")
def filtrar_por_estado():
    resultado=db.groupby("estado")["prima_anual"].mean()
    return resultado.to_dict()
@app.get("/suma_asegurada_por_seguro")
def suma_asegurada_por_seguro():
    resultado=db.groupby("tipo_seguro")["suma_asegurada"].mean()
    return resultado.to_dict()
@app.get("/cantidad_siniestros_por_seguro")
def cantidad_siniestros_por_seguro():
    resultado=db.groupby("tipo_seguro")["siniestros"].sum()
    resultado2=db.groupby("tipo_seguro").size()
    resultado3=resultado/resultado2
    return resultado3.to_dict()
############################11
@app.get("/riesgo/{tipo_seguro}")
def tipo_seguro_num_polizas(tipo_seguro):
        tipo_seguros=db[db["tipo_seguro"]==tipo_seguro]
        if tipo_seguros.empty:
            raise(HTTPException(status_code=404, detail="Tipo de seguro no encontrado"))
        else:
            cantidad_del_seguro=int(len(tipo_seguros))
            promedio_prima=float(tipo_seguros["prima_anual"].mean())
            num_total_siniestros=int(tipo_seguros["siniestros"].sum())
            frec_siniestros=float(tipo_seguros["siniestros"].mean())
            suma_asegurada_promedio=float(tipo_seguros["suma_asegurada"].mean())
            return{
                "tipo_seguro":tipo_seguro,
                "numero_polizas":cantidad_del_seguro,
                "prima_promedio":promedio_prima,
                "siniestros_totales":num_total_siniestros,
                "frecuencia_siniestros":frec_siniestros,
                "suma_asegurada_promedio":suma_asegurada_promedio
            }
################################13
@app.get("/resumen_cartera")
def resumen_cartera():
    numero_de_polizas=int(db["id"].count())
    prima_promedio=float(db["prima_anual"].mean())
    suma_asegurada_promedio=float(db["suma_asegurada"].mean())
    total_siniestros=int(db["siniestros"].sum())
    frecuencia_siniestros=float(db["siniestros"].mean())
    polizas_por_tipo_seguro=db.groupby("tipo_seguro").size().to_dict()
    return{
        "numero_de_polizas":numero_de_polizas,
        "prima_promedio":prima_promedio,
        "suma_asegurada_promedio":suma_asegurada_promedio,
        "total_siniestros":total_siniestros,
        "frecuencia_siniestros":frecuencia_siniestros,
        "polizas_por_tipo_seguro":polizas_por_tipo_seguro
    }
##########################12
@app.get("/grafica/prima_promedio_por_tipo_seguro")
def prima_promedio_por_tipo_seguro():
    resultado=db.groupby("tipo_seguro")["prima_anual"].mean()
    return{
        "tipo_grafica":"barras",
        "ejes":{
            "x":resultado.index.tolist(),
            "y":resultado.values.tolist()
        }
    }
@app.get("/grafica/siniestros_por_estado")
def siniestros_por_estado():
    resultado=db.groupby("estado")["siniestros"].sum()
    return{
            "tipo_grafica":"barras",
            "ejes":{
                "x":resultado.index.tolist(),
                "y":resultado.values.tolist()
            }
        }
@app.get("/grafica_dispercion/edad_contra_prima_anual")
def edad_contra_prima_anual():
    return{
            "tipo_grafica":"dispersion",
            "puntos":db[["edad","prima_anual"]].to_dict(orient="records")
    } #aqui si debo admitir que no supe que hacer y usé IA
