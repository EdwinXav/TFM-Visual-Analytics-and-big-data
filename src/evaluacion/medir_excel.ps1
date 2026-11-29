# Prueba complementaria de escalabilidad de Excel (no es una repetición del escenario B).
# Construye por automatización el mismo libro que describe referencia/procedimiento.md y mide solo
# el trabajo de Excel, sin la parte manual: importación (Power Query), inserción de las fórmulas con
# el cálculo automático (incluye calcularlas, como al trabajar a mano), recálculo completo forzado
# (CalculateFull) y guardado. Comprueba K1 y el número de rechazados.
#
# Uso (PowerShell, con Excel cerrado; un tamaño por llamada para poder cortarla si se alarga):
#   .\src\evaluacion\medir_excel.ps1 -N 10000 -Salida resultados\tiempos\excel_escalabilidad.csv
# El PID de Excel se escribe en <Salida>.pid para poder detenerlo si supera el límite de tiempo.
param([int]$N, [string]$Salida, [int]$Repeticion = 1, [string]$Temporal = $env:TEMP)
$ErrorActionPreference = 'Stop'
$repo = Split-Path (Split-Path $PSScriptRoot)
$lineas = Get-Content "$repo\referencia\procedimiento.md" -Encoding UTF8

# Fórmulas de F2 y F3 (tabla, columna, fórmula), de F4 (fila inicial, fórmula) y de la hoja rechazados
$pasos = New-Object System.Collections.ArrayList; $kpi = New-Object System.Collections.ArrayList
$actual = $null; $f3 = $false; $f4 = $false; $rech = $null
foreach ($l in $lineas) {
    if ($l -match '^### `(tbl\w+)`') { $actual = $Matches[1] }
    if ($l -match '^## F3') { $f3 = $true; $actual = $null }
    if ($l -match '^## F4') { $f3 = $false; $f4 = $true }
    if ($l -match '^## F5') { $f4 = $false }
    if ($l.StartsWith('=LET(')) { $rech = $l }
    $l2 = $l.Replace('\|', '¦')
    if (-not $f3 -and -not $f4 -and $actual -and $l2 -match '^\| `(\w+)` \| `(=.+)` \|$') { [void]$pasos.Add(@($actual, $Matches[1], $Matches[2].Replace('¦', '|'))) }
    if ($f3 -and $l2 -match '^\| `(tbl\w+)` \| `(\w+)` \| `(=.+)` \|$') { [void]$pasos.Add(@($Matches[1], $Matches[2], $Matches[3].Replace('¦', '|'))) }
    if ($f4 -and $l2 -match '^\| [^|]+ \| (\d+) \| `(=.+)` \|$') { [void]$kpi.Add(@([int]$Matches[1], $Matches[2])) }
}
if ($pasos.Count -eq 0 -or $kpi.Count -eq 0 -or -not $rech) { throw "No se han podido leer las fórmulas de procedimiento.md" }

Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(System.IntPtr h, out uint p);'
$x = New-Object -ComObject Excel.Application
$x.Visible = $false; $x.DisplayAlerts = $false; $x.ScreenUpdating = $false
$excelPid = 0; [void][W.U]::GetWindowThreadProcessId([IntPtr]$x.Hwnd, [ref]$excelPid)
Set-Content "$Salida.pid" $excelPid

function Cargar($wb, $ruta, $tabla, $tipos) {
    $q = $tabla + '_q'
    $t = if ($tipos) { "Table.TransformColumnTypes(Cab,{$tipos})" } else { 'Cab' }
    $m = "let Origen = Csv.Document(File.Contents(""$ruta""),[Delimiter="","", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), Cab = Table.PromoteHeaders(Origen, [PromoteAllScalars=true]), T = $t in T"
    [void]$wb.Queries.Add($q, $m)
    $ws = $wb.Worksheets.Add(); $ws.Name = $tabla
    $lo = $ws.ListObjects.Add(0, "OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=`$Workbook`$;Location=$q;Extended Properties=""""", $true, 1, $ws.Range('A1'))
    $lo.QueryTable.CommandType = 2; $lo.QueryTable.CommandText = "SELECT * FROM [$q]"; [void]$lo.QueryTable.Refresh($false); $lo.Name = $tabla
    return $lo
}

$inicio = (Get-Date).ToUniversalTime().ToString('s')
try {
    $wb = $x.Workbooks.Add()
    $raw = "$repo\data\raw\n$N"
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $T = @{}
    $T['tblU'] = Cargar $wb "$raw\usuarios.csv" 'tblU' $null
    $T['tblE'] = Cargar $wb "$raw\inventario.csv" 'tblE' '{"fecha_adquisicion", type date},{"fecha_fin_garantia", type date}'
    $T['tblT'] = Cargar $wb "$raw\tickets.csv" 'tblT' '{"fecha_apertura", type datetime},{"fecha_cierre", type datetime}'
    [void](Cargar $wb "$repo\referencia\catalogos.csv" 'tblCat' $null)
    [void](Cargar $wb "$repo\referencia\sla.csv" 'tblSLA' '{"sla_horas", type number}')
    $tImport = $sw.Elapsed.TotalSeconds

    # Inserción de fórmulas con el cálculo automático: cada columna se calcula al escribirla
    $x.Calculation = -4105
    $sw.Restart()
    foreach ($p in $pasos) { $c = $T[$p[0]].ListColumns.Add(); $c.Name = $p[1]; $c.DataBodyRange.Formula2Local = $p[2] }
    $kw = $wb.Worksheets.Add(); $kw.Name = 'kpi'
    $pl = Import-Csv "$repo\referencia\kpi_plantilla.csv" -Encoding UTF8
    $kw.Range('A1:D1').Value2 = [object[]]@('kpi', 'dimension', 'categoria', 'valor')
    $r = 2; foreach ($f in $pl) { $kw.Cells.Item($r, 1).Value2 = $f.kpi; $kw.Cells.Item($r, 2).Value2 = $f.dimension; $kw.Cells.Item($r, 3).Value2 = $f.categoria; $r++ }
    $ult = $r - 1
    $ini = @($kpi | ForEach-Object { $_[0] }) + @($ult + 1)
    for ($j = 0; $j -lt $kpi.Count; $j++) { $kw.Range("D$($kpi[$j][0]):D$($ini[$j+1]-1)").Formula2Local = $kpi[$j][1] }
    $rs = $wb.Worksheets.Add(); $rs.Name = 'rechazados'
    $rs.Range('A1:C1').Value2 = [object[]]@('tabla', 'clave', 'motivo')
    $rs.Range('A2').Formula2Local = $rech
    $tFormulas = $sw.Elapsed.TotalSeconds

    $sw.Restart()
    $x.CalculateFull()
    $tCalculo = $sw.Elapsed.TotalSeconds

    $k1 = $kw.Range('D2').Value2
    $rechazados = $x.WorksheetFunction.CountA($rs.Range('A:A')) - 1
    $sw.Restart()
    $libro = Join-Path $Temporal "excel_escalabilidad_n$N.xlsx"
    $wb.SaveAs($libro, 51)
    $tGuardar = $sw.Elapsed.TotalSeconds
    $mb = [math]::Round((Get-Item $libro).Length / 1MB, 2)
    $inv = [Globalization.CultureInfo]::InvariantCulture
    $fila = [string]::Format($inv, '{0},{1},{2},{3:F2},{4:F2},{5:F2},{6:F2},{7},{8},{9},{10}', $N, $Repeticion, $inicio, $tImport, $tFormulas, $tCalculo, $tGuardar, $mb, $k1, $rechazados, 'si')
} catch {
    $fila = '{0},{1},{2},,,,,,,,"error: {3}"' -f $N, $Repeticion, $inicio, ($_.ToString() -replace '"', "'")
} finally {
    if ($wb) { $wb.Close($false) }
    $x.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($x)
    Remove-Item "$Salida.pid" -ErrorAction SilentlyContinue
    if ($libro) { Remove-Item $libro -ErrorAction SilentlyContinue }
}
if (-not (Test-Path $Salida)) { Set-Content $Salida 'n,repeticion,inicio_utc,importacion_s,formulas_y_calculo_s,recalculo_completo_s,guardado_s,libro_mb,k1,rechazados,completado' -Encoding UTF8 }
Add-Content $Salida $fila -Encoding UTF8
$fila
