# Guion de demostracion (Seccion 24 del enunciado).
# Requiere la API levantada:  docker compose up -d --build
# Uso:  powershell -ExecutionPolicy Bypass -File docs/demo.ps1 [-BaseUrl http://localhost:8000]
# Compatible con Windows PowerShell 5.1 y PowerShell 7.
param(
    [string]$BaseUrl = "http://localhost:8000",
    [string]$AdminEmail = "admin@example.com",
    [string]$AdminPassword = "changeme_admin_password"
)

$ErrorActionPreference = "Stop"

function Invoke-Api {
    param(
        [string]$Method,
        [string]$Path,
        $Body = $null,
        [string]$Token = $null,
        [switch]$Form
    )
    $headers = @{}
    if ($Token) { $headers["Authorization"] = "Bearer $Token" }
    $params = @{ Method = $Method; Uri = "$BaseUrl$Path"; Headers = $headers; UseBasicParsing = $true }
    if ($Form) {
        $params["Body"] = $Body
        $params["ContentType"] = "application/x-www-form-urlencoded"
    } elseif ($null -ne $Body) {
        $params["Body"] = ($Body | ConvertTo-Json -Compress)
        $params["ContentType"] = "application/json"
    }
    try {
        $response = Invoke-WebRequest @params
        $content = $null
        if ($response.Content) { $content = $response.Content | ConvertFrom-Json }
        return [pscustomobject]@{ Status = [int]$response.StatusCode; Body = $content }
    } catch {
        if (-not $_.Exception.Response) { throw }
        $content = $null
        if ($_.ErrorDetails -and $_.ErrorDetails.Message) { $content = $_.ErrorDetails.Message | ConvertFrom-Json }
        return [pscustomobject]@{ Status = [int]$_.Exception.Response.StatusCode; Body = $content }
    }
}

$script:failures = 0
function Show-Step {
    param([string]$Title, $Result, [int]$Expected, [string]$Detail = "")
    $ok = $Result.Status -eq $Expected
    if (-not $ok) { $script:failures++ }
    $mark = if ($ok) { "OK " } else { "XX " }
    $color = if ($ok) { "Green" } else { "Red" }
    Write-Host ("  [{0}] {1} -> {2} (esperado {3}) {4}" -f $mark, $Title, $Result.Status, $Expected, $Detail) -ForegroundColor $color
    if (-not $ok -and $Result.Body) { Write-Host ("        {0}" -f ($Result.Body | ConvertTo-Json -Compress)) }
}

function Get-Token {
    param([string]$Email, [string]$Password)
    $res = Invoke-Api -Method Post -Path "/auth/token" -Form -Body @{ username = $Email; password = $Password }
    return $res
}

$suffix = [guid]::NewGuid().ToString("N").Substring(0, 8)
$customerEmail = "cliente.$suffix@example.com"
$otherEmail = "otro.$suffix@example.com"
$password = "demoPass123"

Write-Host "`n== 0. Salud de la API" -ForegroundColor Cyan
Show-Step "GET /health" (Invoke-Api -Method Get -Path "/health") 200

Write-Host "`n== 1. Registro de CUSTOMER y autenticacion" -ForegroundColor Cyan
$res = Invoke-Api -Method Post -Path "/auth/register" -Body @{ email = $customerEmail; password = $password }
Show-Step "Registro de $customerEmail" $res 201 ("perfil: " + $res.Body.role)
$res = Invoke-Api -Method Post -Path "/auth/register" -Body @{ email = "hacker.$suffix@example.com"; password = $password; role = "ADMIN" }
Show-Step "Registro intentando role=ADMIN (bloqueado)" $res 422
$res = Get-Token $customerEmail "contrasena-incorrecta"
Show-Step "Login con contrasena incorrecta" $res 401
$res = Get-Token $customerEmail $password
Show-Step "Login del CUSTOMER (OAuth2 password -> JWT)" $res 200
$customerToken = $res.Body.access_token
$res = Get-Token $AdminEmail $AdminPassword
Show-Step "Login del ADMIN inicial" $res 200
$adminToken = $res.Body.access_token
Show-Step "GET /auth/me sin token" (Invoke-Api -Method Get -Path "/auth/me") 401

Write-Host "`n== 2. Perfiles ADMIN y CUSTOMER / 3. Gestion de productos" -ForegroundColor Cyan
$res = Invoke-Api -Method Post -Path "/products" -Token $customerToken -Body @{ name = "Intento"; price = "1.00"; available_stock = 1 }
Show-Step "CUSTOMER crea producto (prohibido)" $res 403
$res = Invoke-Api -Method Post -Path "/products" -Token $adminToken -Body @{ name = "Teclado $suffix"; price = "25.50"; available_stock = 5 }
Show-Step "ADMIN crea Teclado (25.50, stock 5)" $res 201
$keyboardId = $res.Body.id
$res = Invoke-Api -Method Post -Path "/products" -Token $adminToken -Body @{ name = "Mouse $suffix"; price = "10.00"; available_stock = 2 }
Show-Step "ADMIN crea Mouse (10.00, stock 2)" $res 201
$mouseId = $res.Body.id
$res = Invoke-Api -Method Post -Path "/products" -Token $adminToken -Body @{ name = "Gratis"; price = "0"; available_stock = 1 }
Show-Step "ADMIN crea producto con precio 0 (invalido)" $res 422
Show-Step "CUSTOMER lista el catalogo" (Invoke-Api -Method Get -Path "/products" -Token $customerToken) 200
Show-Step "CUSTOMER consulta stock (solo ADMIN)" (Invoke-Api -Method Get -Path "/products/$mouseId/stock" -Token $customerToken) 403

Write-Host "`n== 4. Pedido: crear, agregar items y confirmar" -ForegroundColor Cyan
$res = Invoke-Api -Method Post -Path "/orders" -Token $customerToken
Show-Step "CUSTOMER crea pedido" $res 201 ("estado: " + $res.Body.status)
$orderId = $res.Body.id
Show-Step "ADMIN crea pedido (solo CUSTOMER)" (Invoke-Api -Method Post -Path "/orders" -Token $adminToken) 403
Show-Step "Confirmar pedido vacio (RN-02)" (Invoke-Api -Method Post -Path "/orders/$orderId/confirm" -Token $customerToken) 400
$res = Invoke-Api -Method Post -Path "/orders/$orderId/items" -Token $customerToken -Body @{ product_id = $keyboardId; quantity = 0 }
Show-Step "Agregar cantidad 0 (RN-01)" $res 400
$res = Invoke-Api -Method Post -Path "/orders/$orderId/items" -Token $customerToken -Body @{ product_id = $keyboardId; quantity = 2 }
Show-Step "Agregar 2 Teclados" $res 200 ("total: " + $res.Body.total)
$res = Invoke-Api -Method Post -Path "/orders/$orderId/items" -Token $customerToken -Body @{ product_id = $mouseId; quantity = 3 }
Show-Step "Agregar 3 Mouse (total = 2x25.50 + 3x10.00 = 81.00, RN-06)" $res 200 ("total: " + $res.Body.total)
Show-Step "Confirmar con stock insuficiente de Mouse (RN-03)" (Invoke-Api -Method Post -Path "/orders/$orderId/confirm" -Token $customerToken) 409
$res = Invoke-Api -Method Get -Path "/products/$keyboardId/stock" -Token $adminToken
Show-Step "Stock del Teclado intacto tras el rechazo (atomicidad)" $res 200 ("stock: " + $res.Body.available_stock)
$res = Invoke-Api -Method Patch -Path "/products/$mouseId/stock" -Token $adminToken -Body @{ available_stock = 5 }
Show-Step "ADMIN repone stock de Mouse a 5" $res 200
$res = Invoke-Api -Method Post -Path "/orders/$orderId/confirm" -Token $customerToken
Show-Step "Confirmar pedido" $res 200 ("estado: " + $res.Body.status + ", total: " + $res.Body.total)
Show-Step "Re-confirmar pedido (RN-05)" (Invoke-Api -Method Post -Path "/orders/$orderId/confirm" -Token $customerToken) 409

Write-Host "`n== 5. Descuento de stock y propiedad de pedidos" -ForegroundColor Cyan
$res = Invoke-Api -Method Get -Path "/products/$keyboardId/stock" -Token $adminToken
Show-Step "Stock del Teclado: 5 - 2 = 3 (RN-04)" $res 200 ("stock: " + $res.Body.available_stock)
$res = Invoke-Api -Method Get -Path "/products/$mouseId/stock" -Token $adminToken
Show-Step "Stock del Mouse: 5 - 3 = 2 (RN-04)" $res 200 ("stock: " + $res.Body.available_stock)
Invoke-Api -Method Post -Path "/auth/register" -Body @{ email = $otherEmail; password = $password } | Out-Null
$otherToken = (Get-Token $otherEmail $password).Body.access_token
Show-Step "Otro CUSTOMER consulta el pedido ajeno (RN-07)" (Invoke-Api -Method Get -Path "/orders/$orderId" -Token $otherToken) 403
$res = Invoke-Api -Method Get -Path "/orders" -Token $otherToken
Show-Step "Otro CUSTOMER lista sus pedidos" $res 200 ("cantidad: " + @($res.Body).Count)
Show-Step "ADMIN consulta cualquier pedido" (Invoke-Api -Method Get -Path "/orders/$orderId" -Token $adminToken) 200

Write-Host "`n== Persistencia y pruebas (ejecutar a mano)" -ForegroundColor Cyan
Write-Host "  docker compose down; docker compose up -d"
Write-Host "  Luego, en Swagger (/docs) como ADMIN: GET /orders/$orderId  -> sigue CONFIRMED"
Write-Host "  docker compose exec -T api pytest -v"

if ($script:failures -gt 0) {
    Write-Host "`n$($script:failures) paso(s) no dieron el codigo esperado." -ForegroundColor Red
    exit 1
}
Write-Host "`nTodos los pasos dieron el codigo esperado." -ForegroundColor Green
