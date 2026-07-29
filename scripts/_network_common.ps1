function Test-PrivateIPv4Address {
    param([string]$IPAddress)

    return (
        $IPAddress -match "^10\." -or
        $IPAddress -match "^192\.168\." -or
        $IPAddress -match "^172\.(1[6-9]|2[0-9]|3[0-1])\."
    )
}

function Get-LanIPv4Addresses {
    $addresses = @(
        Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
            Where-Object {
                $_.AddressState -eq "Preferred" -and
                $_.IPAddress -notmatch "^(127|169\.254)\."
            } |
            Select-Object -ExpandProperty IPAddress -Unique
    )

    if ($addresses.Count -eq 0) {
        $addresses = @(
            ipconfig |
                Select-String -Pattern "IPv4" |
                ForEach-Object {
                    if ($_.Line -match ":\s*([0-9]+\.[0-9]+\.[0-9]+\.[0-9]+)") {
                        $matches[1]
                    }
                } |
                Where-Object { $_ -notmatch "^(127|169\.254)\." } |
                Select-Object -Unique
        )
    }

    $privateAddresses = @($addresses | Where-Object { Test-PrivateIPv4Address $_ })
    if ($privateAddresses.Count -gt 0) {
        return $privateAddresses
    }

    return $addresses
}

function Write-LanAccessHint {
    param(
        [int]$FrontendPort = 5500,
        [int]$BackendPort = 8080
    )

    $lanAddresses = @(Get-LanIPv4Addresses)
    Write-Host ""
    Write-Host "Local frontend:  http://127.0.0.1:$FrontendPort/index.html"
    Write-Host "Local backend:   http://127.0.0.1:$BackendPort/api/"

    if ($lanAddresses.Count -eq 0) {
        Write-Host "LAN address:     Not detected. Run ipconfig and use your IPv4 address."
        return
    }

    foreach ($address in $lanAddresses) {
        Write-Host "LAN frontend:    http://$address`:$FrontendPort/index.html"
        Write-Host "LAN backend:     http://$address`:$BackendPort/api/"
    }
}
