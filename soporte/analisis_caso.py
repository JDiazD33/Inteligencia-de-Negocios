from pathlib import Path
import calendar, csv, json, random, math
from statistics import mean
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'entregables'/'soporte'; OUT.mkdir(exist_ok=True)
rng=random.Random(1417)
products=[(1,'Olla mediana','Cocina',85,.61),(2,'Sartén','Cocina',52,.60),(3,'Vajilla básica','Cocina',110,.63),(4,'Utensilios','Cocina',24,.57),(5,'Escoba','Limpieza',18,.56),(6,'Trapeador','Limpieza',23,.57),(7,'Balde','Limpieza',16,.55),(8,'Set de paños','Limpieza',14,.54),(9,'Caja grande','Organización',37,.59),(10,'Organizador','Organización',31,.58),(11,'Canasto','Organización',28,.57),(12,'Perchas','Organización',19,.55)]
stores=[(1,'Centro'),(2,'Norte'),(3,'Sur')]; channels=[(1,'Tienda'),(2,'Web'),(3,'WhatsApp')]
def money(x):return float(Decimal(str(x)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
rows=[]; ticket=0; line=0
season=[.91,.88,.98,.96,1.03,.99,1.13,1.01,1.00,1.06,1.20,1.42]
for t in range(34):
 year=2024+t//12; month=t%12+1
 n=round((460+10*t)*season[month-1])
 for j in range(n):
  ticket+=1; sk=rng.choices([1,2,3],[.40,.33,.27])[0]
  ck=rng.choices([1,2,3],[.73-.007*t,.15+.006*t,.12+.001*t])[0]
  date=f'{year}-{month:02}-{rng.randint(1,calendar.monthrange(year,month)[1]):02}'
  for k in range(rng.choices([1,2,3],[.25,.55,.20])[0]):
   line+=1; pi=rng.randrange(12); p=products[pi]; qty=rng.choices([1,2,3],[.75,.20,.05])[0]
   price=money(p[3]*(1+.02*(year-2024)))
   cost=money(p[3]*p[4]*(1+.06*(year-2024))*(1.08 if year==2026 and p[2]=='Cocina' else 1))
   disc={1:.02,2:.06,3:.04}[ck]+rng.choice([0,0,.02,.04])
   if year==2026:disc += {1:.01,2:.07,3:.02}[ck]
   gross=money(price*qty); discount=money(gross*disc)
   rows.append(dict(LineaID=line,TicketID=f'T{ticket:07}',Fecha=date,ProductoKey=p[0],SucursalKey=sk,CanalKey=ck,Cantidad=qty,PrecioUnitario=price,CostoUnitario=cost,VentaBruta=gross,Descuento=discount,VentaNeta=money(gross-discount),CostoVenta=money(cost*qty)))
base=pd.DataFrame(rows)
# Anomalías adicionales e independientes para probar el control de calidad.
raw=base.copy(); extras=[]
for k in range(25):
 d=rows[100+k].copy();d['LineaID']=line+k+1;d['TicketID']=f'E{k:04}'
 if k<12:d['ProductoKey']=None
 elif k<20:d['Cantidad']=-1
 else:d['Fecha']='fecha_invalida'
 extras.append(d)
raw=pd.concat([raw,base.iloc[:50],pd.DataFrame(extras)],ignore_index=True)
raw.to_csv(OUT/'ventas_fuente_simulada.csv',index=False,encoding='utf-8-sig')
dedup=raw.drop_duplicates(subset=['LineaID']); invalid=dedup['ProductoKey'].isna() | (dedup['Cantidad']<=0) | pd.to_datetime(dedup['Fecha'],errors='coerce').isna()
clean=dedup.loc[~invalid].copy();clean['ProductoKey']=clean['ProductoKey'].astype(int)
assert len(raw)-len(clean)==75 and len(clean)==len(base)
assert clean.LineaID.is_unique and clean.ProductoKey.isin(range(1,13)).all()
assert np.allclose(clean.VentaNeta,clean.VentaBruta-clean.Descuento)
assert (clean[['VentaNeta','CostoVenta','Cantidad']]>0).all().all()
clean.to_csv(OUT/'FactVentas.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(products,columns=['ProductoKey','Producto','Categoria','PrecioBaseSimulado','RatioCostoBase']).iloc[:,:3].to_csv(OUT/'DimProducto.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(stores,columns=['SucursalKey','Sucursal']).to_csv(OUT/'DimSucursal.csv',index=False,encoding='utf-8-sig')
pd.DataFrame(channels,columns=['CanalKey','Canal']).to_csv(OUT/'DimCanal.csv',index=False,encoding='utf-8-sig')
cal=pd.DataFrame({'Fecha':pd.date_range('2024-01-01','2026-12-31')});cal['Anio']=cal.Fecha.dt.year;cal['Mes']=cal.Fecha.dt.month;cal['AnioMes']=cal.Fecha.dt.strftime('%Y-%m');cal.to_csv(OUT/'DimFecha.csv',index=False,encoding='utf-8-sig',date_format='%Y-%m-%d')
clean['Anio']=pd.to_datetime(clean.Fecha).dt.year;clean['Mes']=pd.to_datetime(clean.Fecha).dt.month;clean['AnioMes']=clean.Fecha.str[:7];clean['UtilidadBruta']=clean.VentaNeta-clean.CostoVenta
pmap={p[0]:p[2] for p in products};clean['Categoria']=clean.ProductoKey.map(pmap)
def stat(df):
 v=float(df.VentaNeta.sum());c=float(df.CostoVenta.sum());g=float(df.VentaBruta.sum());n=int(df.TicketID.nunique())
 return dict(ventas=v,costo=c,utilidad=v-c,margen=(v-c)/v,descuento=float(df.Descuento.sum())/g,tickets=n,ticket=v/n,filas=len(df))
a=clean[(clean.Anio==2025)&(clean.Mes<=10)];b=clean[(clean.Anio==2026)&(clean.Mes<=10)]
s25=stat(a);s26=stat(b)
bychannel=[]
for key,name in channels:
 x=stat(b[b.CanalKey==key]);x.update(canal=name,participacion=x['ventas']/s26['ventas']);bychannel.append(x)
bycat=[]
for cat in ['Cocina','Limpieza','Organización']:
 x=stat(b[b.Categoria==cat]);x.update(categoria=cat);bycat.append(x)
monthly=clean.groupby('AnioMes')[['VentaNeta','CostoVenta','UtilidadBruta']].sum().reset_index()
monthly['Margen']=monthly.UtilidadBruta/monthly.VentaNeta
monthly.to_csv(OUT/'resultados_mensuales.csv',index=False,encoding='utf-8-sig')
# Validación temporal a un paso con origen móvil y actualización de observaciones.
y=monthly.VentaNeta.to_numpy();tests=[]
for t in range(28,34):tests.append(dict(mes=monthly.AnioMes.iloc[t],real=y[t],ingenuo=y[t-1],media3=float(np.mean(y[t-3:t])),estacional=y[t-12]))
errors={}
for model in ['ingenuo','media3','estacional']:
 e=np.array([z['real']-z[model] for z in tests]);act=np.array([z['real'] for z in tests]);errors[model]=dict(mae=float(np.mean(np.abs(e))),mape=float(np.mean(np.abs(e/act))*100),rmse=float(np.sqrt(np.mean(e**2))))
selected=min(errors,key=lambda k:errors[k]['mae'])
forecast={'ingenuo':y[-1],'media3':float(np.mean(y[-3:])),'estacional':y[-12]}[selected]
pd.DataFrame(tests).to_csv(OUT/'validacion_pronostico.csv',index=False,encoding='utf-8-sig')
summary=dict(seed=1417,raw=len(raw),duplicates=50,invalid=25,valid=len(clean),quality=len(clean)/len(raw),total=stat(clean),y25=s25,y26=s26,channels=bychannel,categories=bycat,growth=s26['ventas']/s25['ventas']-1,profitgrowth=s26['utilidad']/s25['utilidad']-1,marginchange=(s26['margen']-s25['margen'])*100,discountchange=(s26['descuento']-s25['descuento'])*100,models=errors,selected=selected,forecast=float(forecast),test=tests)
(OUT/'resultados_resumen.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,ensure_ascii=False,indent=2))
