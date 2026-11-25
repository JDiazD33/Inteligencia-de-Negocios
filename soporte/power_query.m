// ===== Parámetro pRuta (Inicio > Administrar parámetros > Nuevo; tipo Texto) =====
// Valor de ejemplo: "C:\Proyecto\soporte\"

// ===== Consulta: Staging_Ventas (clic derecho > desactivar "Habilitar carga") =====
let
    Origen = Csv.Document(File.Contents(pRuta & "ventas_fuente_simulada.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {
        {"LineaID", Int64.Type}, {"TicketID", type text}, {"ProductoKey", type number},
        {"SucursalKey", Int64.Type}, {"CanalKey", Int64.Type}, {"Cantidad", Int64.Type},
        {"PrecioUnitario", type number}, {"CostoUnitario", type number},
        {"VentaBruta", type number}, {"Descuento", type number},
        {"VentaNeta", type number}, {"CostoVenta", type number}}, "en-US"),
    FechaValidada = Table.AddColumn(Tipos, "FechaVenta",
        each try Date.FromText([Fecha], "en-US") otherwise null, type nullable date),
    ConIndice = Table.AddIndexColumn(Table.Buffer(FechaValidada), "Fila", 1, 1, Int64.Type),
    ConMotivo = Table.AddColumn(ConIndice, "Motivo", each
        if [ProductoKey] = null then "Producto nulo"
        else if [Cantidad] = null or [Cantidad] <= 0 then "Cantidad no positiva"
        else if [FechaVenta] = null then "Fecha inválida"
        else null, type nullable text)
in
    ConMotivo

// ===== Consulta: FactVentas =====
let
    Unicos = Table.Distinct(Staging_Ventas, {"LineaID"}),
    Validas = Table.SelectRows(Unicos, each [Motivo] = null),
    Columnas = Table.SelectColumns(Validas, {"LineaID", "TicketID", "FechaVenta",
        "ProductoKey", "SucursalKey", "CanalKey", "Cantidad", "PrecioUnitario",
        "CostoUnitario", "VentaBruta", "Descuento", "VentaNeta", "CostoVenta"}),
    Renombrar = Table.RenameColumns(Columnas, {{"FechaVenta", "Fecha"}}),
    Tipos = Table.TransformColumnTypes(Renombrar, {{"Fecha", type date},
        {"ProductoKey", Int64.Type}, {"PrecioUnitario", Currency.Type},
        {"CostoUnitario", Currency.Type}, {"VentaBruta", Currency.Type},
        {"Descuento", Currency.Type}, {"VentaNeta", Currency.Type},
        {"CostoVenta", Currency.Type}})
in
    Tipos

// ===== Consulta: Auditoria_Errores =====
let
    Unicos = Table.Distinct(Staging_Ventas, {"LineaID"}),
    Cruce = Table.NestedJoin(Staging_Ventas, {"Fila"}, Unicos, {"Fila"},
        "Coincide", JoinKind.LeftAnti),
    Duplicados = Table.AddColumn(Table.RemoveColumns(Cruce, {"Coincide"}),
        "MotivoFinal", each "Duplicado por LineaID", type text),
    Invalidos = Table.AddColumn(Table.SelectRows(Unicos, each [Motivo] <> null),
        "MotivoFinal", each [Motivo], type text),
    Union = Table.Combine({Duplicados, Invalidos}),
    Resultado = Table.SelectColumns(Union, {"Fila", "LineaID", "TicketID", "Fecha",
        "ProductoKey", "Cantidad", "MotivoFinal"}),
    Renombrar = Table.RenameColumns(Resultado, {{"MotivoFinal", "Motivo"}})
in
    Renombrar

// ===== Consulta: DimProducto (igual para DimSucursal y DimCanal) =====
let
    Origen = Csv.Document(File.Contents(pRuta & "DimProducto.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(Encabezados, {{"ProductoKey", Int64.Type},
        {"Producto", type text}, {"Categoria", type text}})
in
    Tipos

// ===== Consulta: DimFecha =====
let
    Inicio = #date(2024, 1, 1),
    Fin = #date(2026, 12, 31),
    Lista = List.Dates(Inicio, Duration.Days(Fin - Inicio) + 1, #duration(1, 0, 0, 0)),
    Tabla = Table.FromList(Lista, Splitter.SplitByNothing(), {"Fecha"}),
    Tipo = Table.TransformColumnTypes(Tabla, {{"Fecha", type date}}),
    Anio = Table.AddColumn(Tipo, "Anio", each Date.Year([Fecha]), Int64.Type),
    Mes = Table.AddColumn(Anio, "Mes", each Date.Month([Fecha]), Int64.Type),
    NombreMes = Table.AddColumn(Mes, "NombreMes", each
        {"Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Set","Oct","Nov","Dic"}{[Mes] - 1},
        type text),
    Trimestre = Table.AddColumn(NombreMes, "Trimestre", each
        "T" & Text.From(Date.QuarterOfYear([Fecha])), type text),
    AnioMes = Table.AddColumn(Trimestre, "AnioMes", each
        Text.From([Anio]) & "-" & Text.PadStart(Text.From([Mes]), 2, "0"), type text),
    InicioMes = Table.AddColumn(AnioMes, "InicioMes", each Date.StartOfMonth([Fecha]), type date)
in
    InicioMes
